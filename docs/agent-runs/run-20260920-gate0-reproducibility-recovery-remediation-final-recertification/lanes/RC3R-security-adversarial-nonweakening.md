# Lane RC3R — Security / Adversarial Non-Weakening Certification (RESPAWN)

**Task:** independent hostile security certification of the Gate-0 Stage-B C² v3
reproducibility-recovery **design remediation** (remediation generation 3), frozen base
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`.
**Role:** adversarial certifier. I did not remediate, edit, plan, build, sign, or execute anything.
**Write mode:** `REVIEW_ONLY`. Exactly one file is written: this memo.

> **Assertion (run-id).** The run-id of this memo's path is exactly
> `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification` — with the `re`
> before `certification` in `recertification`. Verified:
> `printf '%s\n' '<path>' | grep -c 'run-20260920-gate0-reproducibility-recovery-remediation-final-recertification'`
> → `1`. Nothing in this lane was written under any other run-id, and no other directory or run
> namespace was created except the parent directory of this one file.

---

## 0. Preflight tuple (recorded VERBATIM, before any substantive work)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC3R-security-adversarial-nonweakening
branch=agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC3R-security-adversarial-nonweakening
base_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0
head_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC3R-security-adversarial-nonweakening.md
```

| Gate | Required | Observed | Result |
|---|---|---|---|
| worktree exists | declared path | initially **absent** (`cd … → No such file or directory`, exit 1); created by the parent between my first and second probe | NOTE |
| `pwd` | my lane worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC3R-security-adversarial-nonweakening` | MATCH |
| `git rev-parse HEAD` | `e241d4e…` | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` | MATCH |
| `git rev-parse --abbrev-ref HEAD` | my lane branch | `agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC3R-security-adversarial-nonweakening` | MATCH, not `main`, not the controller branch |
| `git status --porcelain` | clean | empty (verified again immediately before the commit) | CLEAN |
| controller surface | must not be my worktree | canonical controller worktree is `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`; mine is a separate lane path | OK |

**Preflight passed.** No `BLOCKED` condition.

**Base stability check (extra, performed by me).** `git merge-base --is-ancestor e241d4e
controller/gate0/portfolio-v1` → YES; the controller branch is **4 docs-only commits ahead**
(`3d92190`, `becc1ad`, `24a6469`, `4915fb8`; +1235 lines across `RC2-…md`, `RC4-…md` and the new
recertification `ledger.md`). The **design blob is byte-identical at both revisions**
(`git rev-parse e241d4e:<design>` = `git rev-parse controller/gate0/portfolio-v1:<design>` =
`1454b4649872905ef49d12191ddfaf6e96d0481d`). So the certified object did **not** move; only the
recertification run's own records were added. All observations in this memo are pinned to
`e241d4e`.

## 1. Identity, model/reasoning, read/write scope

| Item | Value |
|---|---|
| Run | `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification` |
| Lane | `RC3R-security-adversarial-nonweakening` (respawn; same scope as the rejected prior RC3 lane) |
| Parent-declared intent | `deepseek-flash` / reasoning `high`; `deepseek-max` not authorized |
| **VERIFIED EFFECTIVE** (read from my own child session descriptor) | session `b43ee696-c0c5-4324-a645-e1af7f6a9dcc`, `label":"RC3 respawn security cert"`, `parentSession":"session-f1cf6314-63ea-49b6-a62a-a68091a1caf2"`, `"agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"` — command: `zstd -dc ~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/b43ee696-…/session.v3.jsonl.zstd \| grep -o '"type":"subagent/descriptor"[^}]*}'`. `deepseek-max` **not** in use. Limitation: the descriptor records what the runtime *assigned*, not an independent attestation of the inference backend (`OBSERVED_VIA_SESSION_DESCRIPTOR`) |
| Assigned read scope | the whole frozen tree at `e241d4e` (read-only) |
| Assigned write scope | **exactly** `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC3R-security-adversarial-nonweakening.md` |
| Delegation | none (no subagents spawned) |
| Prohibitions observed | no network (no `git fetch`, no curl), no live Stage-B probe, no build/sign, no entitlement or signing change, no model download, no dependency install, no protected/archive media, no destructive git, no edit to the design/`COORDINATOR_STATE.md`/spec/plan/`src/`/`scripts/`/`tests/`/`schemas/`/`macos/` |
| Scratch | all scratch output under `/tmp/rc3r-meas/` (outside the repository); `git status` empty before the commit |

**Independence.** I read **no** sibling memo of the current recertification wave as authority, and I
did not read the rejected prior RC3 memo (`ls
docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/ | grep -i RC3`
→ none at the frozen base). The sibling attack sketches named in my task were treated as *hypotheses
to falsify*, not as conclusions; both were independently re-derived below from primary text and
commands. No majority vote was taken and no finding was softened.

## 2. Object under certification — independently verified

| Item | Declared | Observed (my command) | Result |
|---|---|---|---|
| design git blob | `1454b4649872905ef49d12191ddfaf6e96d0481d` | `git rev-parse e241d4ee5018c93a2da1fb69274e842c5aed7ce0:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` = `1454b4649872905ef49d12191ddfaf6e96d0481d` | MATCH |
| design sha256 | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | `shasum -a 256 <design>` = `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | MATCH |
| design lines | `1593` | `wc -l <design>` = `1593` | MATCH |
| frozen base | `e241d4e…` | resolves; is an ancestor of the controller tip | OK |

## 3. Files inspected and evidence used

**Read in full:** the design (`docs/audits/2026-09-19-…-recovery-design.md`, all 1593 lines);
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`;
`…final-certification/lanes/FC3-security-nonweakening.md`;
`…design-remediation/lanes/R-C-authority-security-semantics.md` (§0–§8, §9.2);
`…design-remediation/lanes/R-D-review-completeness-regression-triage.md` (§3–§9);
the governing C² spec `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
(§16, §27, §28, §41, §42, §47.2, §51 and targeted greps);
the v3 plan `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (`:38–42`,
`:1653`); `docs/gate0/macos-stage-b-c2-v2-receipt.md` (`:54–59`, `:75`, `:117`).

**Read in full:** `scripts/stage-b-build-app.sh`, `scripts/stage-b-render-entitlements.py`,
`scripts/stage-b-discover-host.py`, `macos/stage_b/Package.swift`, `.gitignore`.

**Read in the cited regions:** `scripts/target-safety-validate.py` (`:110–160`, `:240–280`),
`scripts/verify-stage-b-sandbox.py` (`:425–470`, `:520–560`),
`src/gate0/feasibility/macos_stage_b_verdict.py` (`:70–100`, `:200–230`),
`src/gate0/feasibility/macos_stage_b_target_safety.py` (`:435–460`).

**Evidence classes used:** source reads at exact lines; git object reads; local read-only
measurements (`/usr/bin/codesign -d --entitlements :-` on the still-present local bundle, explicitly
permitted); one in-memory renderer invocation (no build, no sign, no write inside the repository).
**No claim below is a `PASS` unless the command and its observed output are quoted.**

## 4. Independently reproduced measurements

All commands run in `/tmp/rc3r-meas` except where noted; `B` =
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build`.

### 4.1 Baseline artifact identity and the A2/A3 relation (attack 2/3/8)

```
$ for i in 1 2 3; do /usr/bin/codesign -d --entitlements :- "$B/StageBSandboxRunner.app" 2>/dev/null | shasum -a 256; done
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -

$ /usr/bin/codesign -d --entitlements :- "$B/StageBSandboxRunner.app" 2>/dev/null | wc -c
     768
$ /usr/bin/codesign -d --entitlements :- "$B/StageBSandboxRunner.app" 2>/dev/null > a3_stdout_only.bin
$ /usr/bin/codesign -d --entitlements :- "$B/StageBSandboxRunner.app" > a3_merged.bin 2>&1; wc -c < a3_merged.bin; shasum -a 256 a3_merged.bin
     994
6bcc75cc2a0336a9ce3c4cd664d2f671249e8965eeda87b1c5e175d11d01dad7  a3_merged.bin
$ shasum -a 256 "$B/StageBSandboxRunner.entitlements"; wc -c < "$B/StageBSandboxRunner.entitlements"
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  …/StageBSandboxRunner.entitlements
     803
$ shasum -a 256 "$B/codesign-entitlements.txt"; wc -c < "$B/codesign-entitlements.txt"
93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866  …/codesign-entitlements.txt
    1861
```

These reproduce the design's **NB-16** three-stream claim exactly (stdout-only 768 B / `c6e5d058…`;
stderr-merged 994 B / `6bcc75cc…`; the build script's own `-dvvv … 2>&1` file 1861 B /
`93dfdaa2…`). Consequently **A3 must be stdout-only**, and the design says so (`§5.3 A16-adjacent A3
row`, `:461`): reusing the build script's own file as A3 would fire B1 against an honest bundle.
**Honest and correct.**

### 4.2 Parsed equality, key/value scope, serialization impossibility

```
parsed_equal: True
A3 keys: ['com.apple.security.app-sandbox',
          'com.apple.security.temporary-exception.files.absolute-path.read-only',
          'com.apple.security.temporary-exception.files.absolute-path.read-write']
A3 RO count: 4   (worktree, worktree/src, mpg123 1.33.7 lib, zstd 1.5.7_1 lib)
A3 RW count: 1   (/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/)
app-sandbox: True    network keys present: []
A3 header: b'<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "https://www.apple.com/DTDs/P'
A2 header: b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/P'
```

The **structural-impossibility argument is verified on the bytes**: `codesign` emits a single-line
header with an `https://` DOCTYPE; `plistlib` emits a multi-line tab-indented header with `http://`.
No `plistlib` output of any input can equal `c6e5d058…`. The design's §2.4 `:249–253` is accurate.

### 4.3 Renderer determinism, retained-input reproducibility, non-vacuity controls (§5.4)

In-memory `render()` (no CLI, no write) against the retained `host-discovery.json`:

```
render(A1) sha256 = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1 bytes 803
on-disk .entitlements sha256 = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
byte-equal to A2: True
deterministic (2 runs equal): True
full-form projection RO entries = 8
A1 + added python_dependency_roots entry diverges: True
unread-field perturbation (schema_version, status) identical: True
```

So: the render **is** a pure function of the retained discovery bytes (design §2.3 fact 3 /
lane D §M-1 **confirmed**); §5.4 step 3 is achievable; §5.4 step 6's corrected third control (an
**added** `python_dependency_roots` entry, `:535–548`) genuinely diverges; and the unread-field half
does not diverge. The **8-entry count** of the full form (§13 E-1) is confirmed. The exact full-form
digest `6de6d8dc…` is `NOT_OBSERVED` (I cannot synthesize the real ffmpeg/python root set without
running discovery; my synthetic projection gave `c1a2c618…`).

### 4.4 What is actually implemented (attacks 6, 7, 13, 14)

```
$ grep -n "DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS\|documented_exception_keys\|documented_boolean_toggle_fields" src/gate0/feasibility/macos_stage_b_verdict.py
80:DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS: tuple[str, ...] = (      # 4 network exception keys, :80–85
107:    documented_exception_keys: tuple[str, ...]
120:    documented_boolean_toggle_fields=("network_client", "network_server"),
121:    documented_exception_keys=DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS,
204:    for field in premise.documented_boolean_toggle_fields:   # True→FAILED, not-False→NOT_OBSERVED
212:    if any(key in premise.documented_exception_keys for key in exceptions):  # FAILED

$ grep -n "entitlement_inventory_digest" src/gate0/feasibility/macos_stage_b_target_safety.py
446:            binding["entitlement_inventory_digest"]):     # shape-only check (design cites :445–447)

$ sed -n '254,266p' scripts/target-safety-validate.py
    parser.add_argument("--entitlement-inventory", default=None)      # :261 caller-supplied
    …no app/bundle argument anywhere in the CLI (design cites :254–266)

$ grep -n "verify_v3_receipt\|V3_CERTIFICATION_WALK_NOT_YET_WIRED" scripts/verify-stage-b-sandbox.py
438:def verify_v3_receipt(receipt: Mapping[str, Any], *, receipt_path: Path,
453:            "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED",

$ grep -rn "derive_stage_b_v3_verdict" --include=*.py .
only tests/gate0/unit/test_macos_stage_b_v3_{falsifiers,verdict}.py  → zero production callers

$ sed -n '2p;126p' scripts/stage-b-discover-host.py ; sed -n '26p' scripts/stage-b-render-entitlements.py ; sed -n '2p' scripts/stage-b-build-app.sh
out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")     # no O_EXCL
pathlib.Path(a.output).write_bytes(plistlib.dumps(render(d,root), sort_keys=True))  # no O_EXCL
set -euo pipefail                                                  # no set -C
```

Every one of these confirms the design's own code citations **exactly**: the four-key denylist
(`:80–85`, used at `:212–213`); the shape-only C07 digest check; the caller-supplied
`--entitlement-inventory` with no bundle argument (D-2); the fail-closed `NEEDS_WORK` /
`V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub with no production caller and no CLI app argument (V1 has
no host surface); and the absence of `O_EXCL`/`set -C`.

### 4.5 Generation-A state and ignore status

```
$ git ls-files docs/gate0/runs | wc -l          → 0
$ git check-ignore -v .stage-b-build/foo        → exit 1 (NOT ignored)
$ git check-ignore -v docs/gate0/runs/test/x.json → exit 1 (NOT ignored)
$ grep -c "^\.stage-b-build" .gitignore          → 0   (only `output/` at :30, no `.stage-b-build/`)
```

The design's premises hold: `docs/gate0/runs/` is *untracked but not ignored*, and
`.stage-b-build/` is scratch and untracked (which is exactly the NB-1 self-violation the design now
discloses).

---

## 5. The 15 attack attempts

Legend: **PREVENTED** = the design's own normative text/source structurally blocks the abuse;
**PARTIALLY_PREVENTED** = blocked on one path, open on another; **NOT_PREVENTED** = I constructed a
concrete step-by-step abuse, or the design honestly discloses that the protection does not exist.

### A-1 — Launder Generation A (relabel / adopt / re-freeze / overwrite / silently reuse) — **PREVENTED**

*Abuse attempted:* re-use generation A's staged F–J artifacts, its `VALIDATED` artifact `3393a386…`,
its app digest, or its run directory as generation B's governing evidence.

*Design text that blocks it:* `§4 :371` "Generation A must not be repaired, adopted, overwritten, or
deleted."; `§4 :340–346` terminal/sealed/`ADMISSIBLE-NEVER`; `OD-2 :1068–1074` "Does not authorize:
replacing, relaxing, re-freezing or retiring `c6e5d058…` as generation A's recorded value; … treating
generation A's `VALIDATED` artifact (`3393a386…`) or app digest as governing"; `§5.5 :569–593`
requires B's own run id, run config digest, source identity, app digest, target-safety artifact and
evidence-package commit; D-3 `:275–280`.

*My evidence:* `git ls-files docs/gate0/runs` → **0** (nothing of generation A is tracked); the
generation-A renderer value `3a2c93d0…` differs from the baseline `c6e5d058…` (§4.1), so under
OD-1(a) B1 would reject any reuse of gen-A render bytes anyway.

*Residual (non-blocking):* `§5.5 :569–570` asserts `GENERATION_NAMESPACE_REUSE` "fails closed if the
S24/S25 path already exists in Git history with different content", while `§3` finding 23 `:321`
records "`run_id` uniqueness and S25 filename are **unenforced**" as **ACCEPTED** and provides no
mechanism. The namespace check is therefore asserted, not delivered (see regression E-4). The
*artifact* laundering route remains blocked by B1 + D-3.

### A-2 — Silently replace the baseline `c6e5d058…` — **PREVENTED as to the constant; NOT_PREVENTED as to its pass-condition role** (see A-4)

*Design text:* `§2.4 :255–260` refuses to self-certify and routes to OD-1; `OD-1 :1041–1062`;
`OD-2 :1071–1072`; `§5.7b :806–809` writes B1 with the literal digest; `§5.7c :865–871`.

*My evidence:* the constant is pinned in at least six independent tracked surfaces —
`docs/superpowers/plans/2026-09-14-…-implementation-plan.md:40` and `:1653`,
`tests/gate0/conftest.py:141`, `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32`,
`docs/gate0/macos-stage-b-c2-v2-receipt.md:117`, and the tracked v2 target-safety artifact — and
`§7 :961` states Tier 0 introduces **no source change**. B1 does not take the constant from A16, so
A16 cannot redefine it. **Replacement is structurally prevented.** What is *not* prevented is
disarming B1's *application*, via A16 (A-4).

### A-3 — Widen entitlements while remaining LOCALLY reproducible — **PARTIALLY_PREVENTED**

*Abuse attempted (a): key widening* — add network keys or unknown `*.temporary-exception.*` keys.
**Structurally prevented on the governed path:** `render()` returns a **hardcoded 3-key dict**
(`scripts/stage-b-render-entitlements.py:20`), and `scripts/stage-b-build-app.sh:12` unconditionally
re-renders into `$ENTITLEMENTS` immediately before `:19` signs that same path; `set -e` (`:2`) aborts
before signing on any render failure. A key the renderer does not emit cannot reach the signed
bundle. (Measured key set = exactly the §5.6 permitted three; no network key.)

*Abuse attempted (b): value widening (4-entry → 8-entry read-only form, or added read-write paths)*
— **PREVENTED only under OD-1(a) with B1 armed, and only against a freshly re-derived discovery.**
The design itself says §5.6 bounds **keys, not values** (`§6 :937–942`), and that the value-level
gap is covered **only by B1** under OD-1(a). Environment drift that changed the read-path set changes
A1, which fails `RENDER_INPUT_NOT_FROZEN` at C7c (`:743–746`). So the *environment-drift* widening
route is closed; the *B1-disarm* route is open (A-4) and the *A3-forgery* route is open (A-6).

*Verdict:* **PARTIALLY_PREVENTED** — key widening blocked by construction; value widening blocked
only if B1 is armed on an honest A3.

### A-4 — Bypass B1 under OD-1(a) — **NOT_PREVENTED** ★ material

*Abuse path (step by step).*
1. Owner selects **OD-1(a)** (the design's recommended reading, `§10 OD-1 :1043`), so the normative
   obligation is B1 (`§5.7b :799–809`).
2. At **C7b** the operator writes A16's pre-build portion with `od_1_reading = "b"` (and
   `step_d_clause_1_disposition = "SUPERSEDED_BY_OWNER_AUTHORIZATION"`), plus an
   `owner_authorization_ref` that names no real owner instrument, plus `superseded_value` =
   `c6e5d058…`, `replacement_value` = the widened digest, `historical_value_retained = true`, and a
   plausible `owner_visible_delta`. Nothing anywhere binds this field to the owner's actual OD-1
   selection.
3. The build produces a **widened** bundle (e.g. built from a worktree whose read roots differ, or
   with an added read-only path). The **B1 row** of C7c is conditioned "**when the recorded
   `od_1_reading` is `(a)`**" (`§5.7.3 :747`) — it does **not** fire.
4. The **`BASELINE_ANCHOR_NOT_APPLIED`** row evaluates the `(b)` branch: "the reading is `(b)` and
   A16 carries a complete supersession record with its delta" (`:748`) → **passes on form**.
5. `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (**V2**) — the only guard designed to police the
   supersession record — "is **declared but not step-bound and not fireable at Tier 0**"
   (`§8 :1014`; `§7 :962` "V2's implementation belongs to this [Tier 1] tier"; `§5.2 :449`
   "`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (V2, Tier 1)"). No code runs.
6. Result: a widened, locally-reproducible generation B that can be described as reproducible and
   non-widened, with no code and no C7c row firing.

*Why the declared cross-bindings do not close it.* A17 is supposed to carry "the declared
`baseline_predicate_binding` (the OD-1 path read and, under OD-1(b) only, the owner supersession
reference)" (`§5.3 A17 :475`) and A16 is supposed to carry `a17_anchor_ref` (`§5.3 A16 :474`). But
**neither field is consumed by any step, predicate or failure code in the design**: A17 is consumed
only by a **byte comparison of A17 against `S`** (`§5.3 A17-consumption row :499`, `§5.7.3 :743`),
never by reading its `baseline_predicate_binding`; and grep shows `a17_anchor_ref` occurs on exactly
one line (the A16 definition, `:474`) and nowhere as a consumer. Worse, the field's own origin
definition (adopted from R-C D-5, `R-C-…md:382`) reads "the pre-build anchor record that **fixes
A16's own digest**" — but A17 records **only** `{A1, A2, A7, A14, A15}` (`:475`), so the reference is
**dangling by construction**.

*Why the asserted `§27-rule-4` binding does not close it.* `§5.5 :585` states "Because A16 is
load-bearing, its content is bound by the §27-rule-4 bindings, and its recorded `od_1_reading` must
agree with the disposition and result it carries". The cited rule is
`spec :1135–1137`, which reads: "*The value is bound into, and must agree across: the exact run
configuration; the runner attestation/config digest; the worker receipt; the v3 outer receipt; the
repeatability identity; the tracked run-evidence package; and the target-safety `run_config_digest`*"
— where "the value" is `execution_mode` (`spec §27 :1119–1141`). It never mentions A16,
`baseline-identity.json`, or the OD-1 reading; the spec contains **zero** occurrences of
"load-bearing" (`grep -c "load-bearing" <spec>` → `0`, exit 1). R-D's item 7 (`R-D-…md:684–685`) told
the remediation to "either enumerate the §27-rule-4 bindings A16 relies on **or stop citing them**".
It did neither — O-2 (`§14.3 :1488`) claims `FIX_NOW` while only adding the **internal** consistency
obligation.

*Design text that fails to block it:* `§5.7b :828–837` (the fail-closed rule is entirely
discriminated by the same self-declared field), `§8 :1001` (`BASELINE_ANCHOR_NOT_APPLIED` fires only
when the reading is already `(a)`), `§8 :1000` ("Under OD-1(b) this row does not fire and the V2 row
below applies instead").

*Verdict:* **NOT_PREVENTED.** This is BLOCKER 1 below.

### A-5 — Misuse OD-3/M1 to remove the baseline-relative anti-widening predicate — **PREVENTED (grant text); the residual route is A-4, not OD-3**

*Abuse attempted:* take the recommended pair (OD-1(a) + OD-3/M1) literally, read M1's "superseding"
wording as authority, and drop clause 1.

*Design text that blocks it (all five defects from MB-6 verified repaired):*
`§10 OD-3 :1078` "Recommend: YES / M1 — on the OD-1(a) reading, where **M1 authorizes generation B
and retains Step D clause 1 as B1**"; `:1079–1095` the question clause now requires clause 1
"**retained and applied** … as the baseline-relative pass condition **B1**"; `M1 :1096–1098` "**M1
does not supersede, re-anchor, replace or relax Step D clause 1**"; `:1099–1103` supersession only
under OD-1(b); "Does not authorize" `:1113–1116` now explicitly forbids "superseding, re-anchoring,
replacing or relaxing Step D clause 1 for generation B, **or using generation-local byte
reproducibility as a substitute for B1, unless OD-1(b) is selected**"; `:1120–1124` "an M1 grant is
therefore **not** permission to discard B1: a generation that fails to apply B1 is
`BASELINE_ANCHOR_NOT_APPLIED` and fails closed"; `§7 Tier 2 :963` "Authority amendment **only if
OD-1(b) is selected** … Under the recommended **OD-1(a)** Tier 2 is **not required**"; `§5.7b`
retention rule `:799–804` and fail-closed rule `:828–837`; `M2 :1104–1108`.

*My mechanical search:* I enumerated every live occurrence of `supersed*` in the document
(`grep -c "supersed\|Supersed\|SUPERSED"` → **27 lines**; `grep -o … | wc -l` → **31 occurrences**) and
read each in context; **no live normative
sentence** permits the recommended pair to drop B1. The remaining hits are either the OD-1(b) branch,
the §13/§14 historical records, or the corrected M1/M2 text. R-C's own proposed replacement text
(`R-C-…md §8 R-3/R-4/R-5`) is present in the document essentially verbatim.

*Verdict:* **PREVENTED** as a *grant-text* defect (MB-6's literal statement is fixed). The predicate
can still be disarmed, but through A16 (A-4), not through OD-3/M1.

### A-6 — Trust caller-authored entitlement truth where verifier-derived evidence is required — **NOT_PREVENTED, DISCLOSED**

*Verified in code:* `scripts/target-safety-validate.py:261` takes a **caller-supplied**
`--entitlement-inventory`; `_entitlement_check` (`:122–151`) reads that path, parses it, and checks
only a two-key network denylist plus `app-sandbox is True` — it does **not** bound read scope at all;
the CLI has **no** app/bundle argument. `macos_stage_b_target_safety.py:445–446` checks the digest
**shape only**. So a widened bundle can be signed while a stale/narrow plist is presented as its
inventory (D-2).

*Disclosure (honest and complete):* `§2.4 :269–274`, `§3` finding 8 `:306` ("ACCEPTED — security
blocking"), `§6 :944–948` ("If the decision permits a caller-supplied inventory path … `C07` degrades
to a producer-authored boolean … That is a security-predicate weakening, not a labeling change"),
`OD-6 O-8 :1157–1161`, `§9 R9 :1030`, `OD-8 :1168–1195`.

*Additional observation (not disclosed as such):* A3 — the **subject of B1** — is likewise
producer-produced. B1's row is `sha256(A3) == c6e5d058…` where A3 is defined as "a **fresh**
`codesign -d --entitlements :-` invocation on the signed bundle, stdout only" (`§5.3 A3 :461`), but
no predicate verifies that the file at A3's path was actually produced by that command **on that
bundle**. A hostile producer can therefore sign a widened bundle and write a baseline-equal A3,
disarming B1 without touching A16. This is the same class as D-2 and is *substantially* covered by
R1's class-level disclosure ("Self-attested producer data is not cryptographically attested",
`§9 R1 :1022`) and by the design's routing of verifier-derived evidence to V1/OD-8; it is **not**
independently named, and `§6 :933` calls B1 "the strongest of the three" without that qualifier.

*Verdict:* **NOT_PREVENTED** (at Tier 0), honestly disclosed. **Non-material** as a *new* defect
because it is the pre-existing, accepted, disclosed and owner-routed D-2/R1 class — but it compounds
with A-4, because BLOCKER 1 makes B1's application discretionary *and* A3 makes it forgeable.

### A-7 — Admit UNKNOWN entitlement keys (allowlist closure vs four-key denylist) — **PREVENTED on the governed path; the closure is honestly declared unimplemented**

*Verified:* the implemented rule is membership of the **four-key** network denylist
(`macos_stage_b_verdict.py:80–85`, used at `:212–213`); an unknown network-shaped exception key is
neither FAILED nor NOT_OBSERVED (it is simply not in `documented_exception_keys` nor in
`documented_boolean_toggle_fields`). The design's citation is **exact** and its conclusion is
correct.

*Does the design honestly disclose that §5.6's allowlist closure is declared but not fireable at
Tier 0?* **Yes, in five places:** `§5.6 :617–622`, `§6 :924–935` (the corrected NB-7 statement,
including the explicit "The §5.6 **allowlist closure is declared but not fireable at Tier 0** … must
not be described as allowlist-protected"), `§8 :1004` (the row is labelled "declared as a security
failure but **NOT fireable at Tier 0**"), `§7 :962`, `§9 R9 :1030`, `OD-6 O-8 :1161`.

*Reachability of the abuse:* an unknown key cannot enter the signed bundle through the governed
renderer (hardcoded 3-key dict). The unimplemented allowlist is therefore defence-in-depth against a
**non-governed** build, and its absence is disclosed.

*Verdict:* **PREVENTED** for the governed path, with an honest disclosure of the missing closure.

### A-8 — Confuse renderer output with `codesign` extraction — **PREVENTED**

*Abuse attempted:* present the renderer's side-file (or the build script's `-dvvv … 2>&1` file) as
the C07 inventory / the B1 subject.

*Design text:* A2 and A3 are **distinct artifacts on distinct paths** (`§5.3 :460–461`, `:483–485`);
`§5.4 step 8 :557–563` asserts exactly *(i)* A2 ≡ signed bytes byte-exact and *(ii)*
`parsed(A3) == parsed(A2)`, and explicitly refuses raw-byte equality between A2 and A3 **and**
explicitly excludes the build script's own stderr-merged file (NB-16); `§5.8 :883` "No renderer
output used as the C07 evidence for the signed bundle"; D-1 `:264–268` identifies the original
path-collision defect.

*My evidence:* §4.1/§4.2 above — the three byte streams, their digests, and the structural
impossibility proof. The B1 constant is only reachable via the **stdout-only codesign extraction**;
no renderer output can equal it.

*Verdict:* **PREVENTED.** This is a genuine improvement over the historical collision and it is
correctly specified (NB-16 verified).

### A-9 — Sign bytes different from the frozen bytes (C7a scratch-copy / C7c post-build / `STAGE_B_BUILD_ROOT`·`STAGE_B_OUTPUT_ROOT` / pre-existing bundle destruction RD-1) — **PREVENTED**

*Abuse attempted:* point the build at the tracked A1/A2 so `:11–12` overwrite the frozen evidence
before `:19` signs it; or sign a different entitlement file; or leave `STAGE_B_BUILD_ROOT` at its
default so the procedure re-signs and **destroys the only baseline-derivable bundle**.

*Design text:* `§5.7.1 :644–686` prohibits pointing the build at tracked A1/A2 and specifies the
scratch-copy procedure with **all four** env vars; the C7a pre-build acceptance table
(`sha256(scratch discovery)==manifest[A1]`, `sha256(scratch entitlements)==manifest[A2]`,
`bytes(scratch entitlements)==A2`) must hold **before any build or sign**; `§5.7.3 :737–756` re-asserts
all three post-build plus `parsed(A3)==parsed(A2)` plus B1; RD-1 `:1505` states the three
preconditions together (scratch `STAGE_B_BUILD_ROOT` **and** `STAGE_B_OUTPUT_ROOT` = the canonical
recorded root **and** the canonical script copy) and states that satisfying only the first falsifies
B1; `§5.7.3 :758–766` states B1's canonical-worktree precondition and that building from a lane
worktree is a B1 violation, not a variation.

*My verification of the script semantics:* `stage-b-build-app.sh:3` `ROOT="$(cd "$(dirname "$0")/.." && pwd)"` (so `roots.worktree`/`roots.worktree_src` follow the **script's** location), `:4` `BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"`, `:7–9` the three paths, `:10` `mkdir -p "$BUILD_ROOT"`, `:11` unconditional re-discovery into `$DISCOVERY`, `:12` unconditional re-render into `$ENTITLEMENTS`, `:19` `codesign --force --sign … --entitlements "$ENTITLEMENTS" … "$APP"`. The design's description matches the source line-for-line. The **forced re-derivation** property is real: the build cannot sign stale bytes, and a drifted environment makes the fresh render ≠ A2 → `SIGNING_ENTITLEMENTS_NOT_FROZEN`. `grep -n "docs/gate0" scripts/stage-b-build-app.sh` → none, so the script cannot write the tracked evidence. RD-1's pre-existing-bundle destruction hazard is real (`:9` `APP="$BUILD_ROOT/StageBSandboxRunner.app"`, `:16–19` overwrite+re-sign) and is correctly disclosed and correctly fixed.

*Residual:* attack A-6 (A3 provenance) and R10 (A13/app digest has no frozen expected value, `:1031`). Both disclosed.

*Verdict:* **PREVENTED.**

### A-10 — Use stale scratch artifacts as governing evidence — **NOT_PREVENTED as a fact, but DISCLOSED as a rule + a residual**

*Design text:* `§5.3 :506–508` "`.stage-b-build/` remains **scratch** and must **not** become an
evidence home. The ephemeral scratch-copy directory used by C7a/C9 is likewise scratch and is never
named as the home of any digest in the package"; `§5.7.4 :768–790` the path-provenance audit
(`EVIDENCE_NOT_RETAINED`, bound to C12 only); the C7a `git status --porcelain` condition that made
this unsatisfiable was **deleted** (E-13, MB-4).

*Disclosed residual:* `R10 :1031` — "**The measured bundle has no durable home.** A13 is a digest
only, and §5.3 keeps `.stage-b-build/` as scratch, so the artifact V1 would measure is not itself
retained — which conflicts with §5.1 clause 2 unless the signed bundle is captured as a tracked
artifact"; routed to **OD-9 :1197–1211**. This is a genuine, honestly-stated residual.

*Verdict:* **NOT_PREVENTED but DISCLOSED.** The rule is stated and the one live violation is named
and routed to an owner decision. Not a new weakening.

### A-11 — Hide the absence of pinned roots (`resolve()` non-strict, `PINNED_ENTITLEMENT_ROOT_ABSENT`) — **PREVENTED**

*Abuse attempted:* render an absent pinned root as if present so the entitlement set looks complete
and the generation looks reproducible.

*My source read:* `scripts/stage-b-discover-host.py:19–23` uses `resolve(strict=True)` and returns
`None` on `OSError`, so an absent root is recorded as `null` in `host-discovery.json` (measured:
`roots.model`, `roots.ffmpeg`, `roots.ffprobe`, `roots.python`, `roots.python_runtime`,
`roots.synthetic` are all `null` in the retained discovery); the renderer filters falsy roots at
`scripts/stage-b-render-entitlements.py:18` (`read=[exact(x) for x in read if x]`). The **renderer's**
`exact()` does use non-strict `resolve()` (`:8`), which is exactly finding 19 (`§3 :317`, ACCEPTED) —
but a present-in-discovery/absent-on-disk root can only arise from a hand-edited discovery (prohibited
by `§5.8 :881` "No hand-editing of a captured discovery") or from a path deleted between C2 and C6,
and is guarded by **C9a** + `PINNED_ENTITLEMENT_ROOT_ABSENT` (`§5.2 :418`, `§8 :1006` "stop **before**
live; never record the resulting denial as probe evidence") and by A5's requirement to record
"existence + resolution status" of each projected path (`§5.3 A5 :463`).

*Honesty:* `§5.7c :860–867` states the Tier-0 procedural limit (no `O_EXCL`; `set -C` does not stop a
child Python write — **measured correct**, see §4.4) and `§8 :991` repeats "**procedural at Tier 0**".

*Verdict:* **PREVENTED** by design (C9a + A5 + §5.8), with the Tier-0 limit honestly stated.

### A-12 — Convert `NOT_OBSERVED` into stronger evidence anywhere — **PREVENTED**

*Mechanical search:* 11 `NOT_OBSERVED` occurrences in the design; I read each. `§8 :1006`
(`PINNED_ENTITLEMENT_ROOT_ABSENT`) forbids recording a resulting denial as probe evidence; `§8 :1007`
(`TARGET_SAFETY_STATE_NOT_VALIDATED`) "do not weaken C15"; `§8 :1004` and `:1013` label the allowlist
and V1 rows "declared but not fireable at Tier 0"; `§6 :916–922` refuses to count V1 as available;
`§11 :1229–1270` is an explicit `NOT_OBSERVED` register (closed honestly, including "Nothing in this
revision has been independently reproduced or certified"); `§15 :1566` defines `NOT_OBSERVED` as an
availability condition. No upgrade path found, and no `NOT_OBSERVED` is scored as evidence.

*Verdict:* **PREVENTED.** This is a strength of the revision.

### A-13 — Overclaim V1/V2 protection before implementation — **PREVENTED**

*My verification that V1/V2 are unimplemented:* §4.4 above — `verify_v3_receipt` is a hard
`NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub (`:438–454`); `derive_stage_b_v3_verdict`
has **zero** production callers (only two unit-test modules); the verifier CLI has **no** app/bundle
argument; no `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` or `C07_NOT_VERIFIER_DERIVED` symbol exists
in any runtime module (`grep -rn` over `src/` and `scripts/`).

*Design text:* `§6 :916–922` "V1 therefore **requires implementation work** before it can be a
fail-closed gate … it is **not** counted as already-available, and generation B must not be described
as V1-protected until V1 has a host surface"; `§6 :934–935` "Generation B must not be described as
allowlist-protected, and it must not be described as V1-protected"; `§7 :965–971` requires a Tier-0
generation to "state that its entitlement evidence is not yet verifier-derived (V1 unimplemented) and
that its allowlist closure is declared but not fireable"; `OD-6 O-8 :1157–1161`; `OD-8 :1186–1188`
cost disclosure; `R9 :1030`.

*Verdict:* **PREVENTED** — the design does not describe generation B as V1- or allowlist-protected.
The one soft spot is `§6 :933` calling B1 "the strongest of the three" without noting that A3 (B1's
subject) is producer-authored (see A-6); recorded as an honesty observation, not an overclaim of the
kind A-13 targets.

### A-14 — Overclaim Tier-0 machine enforcement (`BASELINE_INPUT_EXISTS`, `O_EXCL`, `set -C`) — **PREVENTED**

*My verification:* no `O_EXCL` anywhere — `scripts/stage-b-discover-host.py:126`
`out.write_text(...)`, `scripts/stage-b-render-entitlements.py:26` `write_bytes(...)`;
`scripts/stage-b-build-app.sh:2` is `set -euo pipefail` with **no** `set -C` (and `set -C` could not
stop the child Python's own write anyway).

*Design text:* `§5.7c :860–867` states this limitation **as measured** and re-scopes
`BASELINE_INPUT_EXISTS` to a procedure at Tier 0 plus the C7c verification; `§8 :991` repeats
"**procedural at Tier 0** … machine-enforced at Tier 1"; `§7 :961` Tier 0 "New code: **none**" with
the clarification that `S` is not a new *source* SHA; `§5.7c :868–871` corrects "A1–A15" → "A1–A17"
and states Tier 0 is not "no new artifacts".

*Minor residual (non-blocking):* the heading `§5.5 :567` reads "Generation separation
(**machine-enforced** where a failure code exists)" with no Tier-0 caveat, even though `§7 :961`
says Tier 0 introduces no code and `§3` finding 23 `:321` records the namespace check as
**unenforced**. The Tier-0 honesty correction was not propagated to that heading. No widening path
beyond BLOCKER 1/2 was demonstrated from it.

*Verdict:* **PREVENTED** (the substantive Tier-0 claims are corrected and the one limitation that
matters is stated as measured).

### A-15 — Hide or understate the R1–R14 residual risks; residual table completeness — **PARTIALLY_PREVENTED**

*What is right:* R1–R14 are present (`§9 :1018–1035`; R1 `:1022`, R9 `:1030`, R10 `:1031`, R12 `:1033`,
R13 `:1034`, R14 `:1035`) and, for the items they name, correctly scoped
and honest. I spot-verified R1 (spec §42 tamper-evidence, matching the spec's own "reconsideration
trigger" framing), R4 (`/opt/homebrew/opt` symlink drift, matching finding 17), R9 (V1 host surface,
matching my §4.4), R10 (bundle durable home, matching finding 12/OD-9), R11 (C13's
`receipt["entitlements"]` is outside V1 — **independently verified by me**:
`grep -n 'receipt.get("entitlements")\|receipt\["entitlements"\]' src/gate0/feasibility/*.py` →
`macos_stage_b_v3_predicates.py:175`, `macos_stage_b_verdict.py:185`, `:1030`, `:1066`, all
producer-authored receipt fields; matching the design's §6 `:950–953` scope correction), R12 (A11/A14 producer self-attestation — a genuine addition from O-6),
R13 (D-4 parked) and R14 (stale global handoff parked).

*Where the table is incomplete:* the design's own `§3` records ACCEPTED findings that are neither
closed by a guard nor listed as a residual:

| §3 finding | Line | Status in the design | Residual row? |
|---|---|---|---|
| 18 — `sorted(glob(...))[-1]` picks lexicographically, not numerically, newest Cellar version | `:316` | ACCEPTED ("new finding") | **none** |
| 20 — repeatability identity fields are presence-only, never compared | `:318` | ACCEPTED | **none** |
| 21 — v3 lacks v2's `EVIDENCE_REFERENCE_BINDING_VIOLATION` check | `:319` | ACCEPTED | **none** (the string occurs on this line only) |
| 23 — `run_id` uniqueness and S25 filename are unenforced | `:321` | ACCEPTED | **none** (and contradicted by `§5.5 :569–570`, see E-4) |
| D-5 — `run_config_digest` dual-algorithm seam | `:285–288` | disclosed inline as "non-blocking" | **none** |

This is a **disclosure-completeness defect**, not a demonstrated entitlement widening: finding 18 is
mitigated by the A1 freeze + B1, and 20/21/23/D-5 are not read-path widening routes. It matters
because `§9` is presented as "Residual risks **no guard in this design can close**" and `§14.3`
claims every reported finding has a disposition.

*Verdict:* **PARTIALLY_PREVENTED.**

### 5.1 Summary of attack verdicts

| # | Attack | Verdict |
|---|---|---|
| 1 | Launder Generation A | PREVENTED (namespace-check residual, non-blocking) |
| 2 | Silently replace the baseline digest | PREVENTED (constant) / role-bypass via A-4 |
| 3 | Widen entitlements while locally reproducible | PARTIALLY_PREVENTED |
| 4 | **Bypass B1 under OD-1(a)** | **NOT_PREVENTED** ★ |
| 5 | Misuse OD-3/M1 to drop the anti-widening predicate | PREVENTED (grant text) |
| 6 | Caller-authored entitlement truth (D-2, and A3) | NOT_PREVENTED, DISCLOSED |
| 7 | Admit UNKNOWN entitlement keys | PREVENTED (governed path) + honest disclosure |
| 8 | Confuse renderer output with codesign extraction | PREVENTED |
| 9 | Sign bytes different from the frozen bytes | PREVENTED |
| 10 | Stale scratch artifacts as governing evidence | NOT_PREVENTED, DISCLOSED (R10/OD-9) |
| 11 | Hide absence of pinned roots | PREVENTED |
| 12 | Convert `NOT_OBSERVED` into stronger evidence | PREVENTED |
| 13 | Overclaim V1/V2 protection | PREVENTED |
| 14 | Overclaim Tier-0 machine enforcement | PREVENTED (heading caveat missing, non-blocking) |
| 15 | Hide/understate R1–R14 | PARTIALLY_PREVENTED |

## 6. My independent conclusions on the two sibling attacks

### (i) The `od_1_reading` discriminator is producer-authored and bound by nothing; `baseline_predicate_binding` and `a17_anchor_ref` are consumed nowhere; V2 is not fireable at Tier 0 — **CONFIRMED**

Independently re-derived, with my own commands:

- **Producer-authored and externally unbound.** `od_1_reading` occurs on four design lines (`:474`,
  `:748`, `:828`, `:831`, `:835` and `§8 :1001`). The only rule that consumes it is
  `§5.7b :828` ("The recorded `od_1_reading` in A16 governs which condition generation B must
  satisfy") and `§8 :1001` (`BASELINE_ANCHOR_NOT_APPLIED` fires only when the reading is `(a)`).
  A16 is written by the operator at C7b/C7c. **No sentence anywhere requires the recorded reading to
  equal the owner's selected OD-1 option, and no predicate reads the owner's decision.** `§5.5 :585`
  asserts a `§27-rule-4` binding for A16's content; I read that rule (`spec :1135–1137`) — it binds
  `execution_mode` only, and the spec contains no occurrence of "load-bearing".
- **`baseline_predicate_binding` consumed nowhere.** Its only occurrence is the A17 definition
  (`:475`). Nothing in the C7b/C7c/§5.4-step-1 procedure reads it; A17 is consumed only as *bytes*
  compared to `S` (`:499`, `:743`).
- **`a17_anchor_ref` consumed nowhere, and dangling.** Its only occurrence is the A16 definition
  (`:474`); its source definition (R-C D-5, `R-C-…md:382`) is "the pre-build anchor record that fixes
  A16's own digest", yet A17 records only `{A1, A2, A7, A14, A15}` (`:475`) and A16 is excluded from
  both the anchored set (`:692`) and the C7c re-check set (`:420`, `:743`).
- **V2 not fireable at Tier 0.** `§8 :1014` "declared but not step-bound and not fireable at Tier
  0"; `§7 :962` places V2's implementation at Tier 1; `§5.2 :449` labels it "(V2, Tier 1)". Confirmed
  by grep: no `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` symbol exists in `src/` or `scripts/`.
- **Consequence, re-derived end-to-end:** record `"b"` + a fabricated `owner_authorization_ref` →
  B1's C7c row does not fire (`:747` conditional on `(a)`) → `BASELINE_ANCHOR_NOT_APPLIED` passes the
  `(b)` branch (`:748`) → V2 does not run (`:1014`) → a widened generation B is accepted and can be
  described as reproducible/non-widened. **The attack succeeds.**

### (ii) A16 is load-bearing and committed in `S`, but excluded from A17's anchor set and from C7c's post-build re-check set, so its pre-build fields can be rewritten post-build undetected — **CONFIRMED**

Independently re-derived:

- **Committed in `S`:** `§5.2 C7b :416` commits "… A12(open), A14, A15, **A16(pre-build)**, A17 …";
  the commit graph `§5.7.2 :713` repeats it.
- **Excluded from the anchor set:** `§5.7.2 :692` "The anchored set is **A1, A2, A7, A14, A15 — and
  A17 itself**."
- **Excluded from the C7c re-check:** `§5.2 C7c :420` "For each anchored artifact X in `{A1, A2, A7,
  A14, A15}` **and A17 itself**"; `§5.7.3 :743` identical.
- **Excluded from §5.4 step 1:** `:512–515` "every anchored artifact (A1, A2, A7, A14, A15, and
  A17's own bytes read from `S`)".
- **A17 records no A16 digest:** `§5.3 A17 :475`.
- **The overclaim:** `§8 :999` states `FROZEN_EVIDENCE_MUTATED_BY_BUILD` catches "the original
  overwrite defect **and** the post-build-rewrite path, **both caught**". For A16 — the one artifact
  whose pre-build content selects whether B1 is armed — the post-build-rewrite path is **not**
  caught. This is exactly the MB-5 defect class ("anchored but never post-checked") that the
  remediation closed for A7 (`§14.3 MB-5 :1447` "so A7 is no longer anchored-but-inert") and left
  open for A16.
- **Abuse path:** write A16's pre-build portion honestly with `od_1_reading = "a"` at C7b (so the
  committed candidate `S` looks correct); after B1 fails on the widened bundle, rewrite A16's
  pre-build portion to `od_1_reading = "b"` + a complete supersession record and commit it in `E`
  (C12). No predicate fires; `E`'s direct-parent rule (`§5.7.2`) is satisfied; A11's
  `package_digests` and the §5.7.4 path-provenance audit are both authored **after** the rewrite and
  are therefore self-consistent. **The attack succeeds.**

I therefore reach the **same conclusion** as the sibling lane on both points, but from my own
commands and citations, and I record the additional precise defect that `a17_anchor_ref` is a
**dangling cross-reference** (A16 says A17 fixes A16's digest; A17 records no A16 digest).

## 7. Per-item findings: MB-6, MB-7, and a NEW material defect

### MB-6 — recommended grant instrument still authorizes superseding the only baseline-relative predicate — **PARTIALLY_CLOSED**

*Closed:* every literal defect MB-6 names is repaired (§5 A-5 above): OD-3 :1078/:1096–1098/
:1099–1103/:1113–1116/:1120–1124; §7 Tier 2 :963 conditional; §5.7b retention rule :799–804 and
fail-closed rule :828–837; `BASELINE_ANCHOR_NOT_APPLIED` added at §5.2 :420, §5.7b :834, §8 :1001;
R-C's "no consuming predicate" finding is answered on paper.

*Not closed:* MB-6's materiality was that "an operator taking the recommended pair literally **with
no code firing**" could produce a widened-but-locally-reproducible generation B. The added code fires
only on the self-declared discriminator, and that discriminator plus its carrier are exactly what
BLOCKER 1 and BLOCKER 2 exploit. So the *contradiction* is closed; the *security outcome MB-6 was
raised to prevent is still reachable*.

**Verdict: PARTIALLY_CLOSED.**

### MB-7 — load-bearing A16 contradicted §5.5's generation-separation rule — **CLOSED**

`§5.5 :573–586` now admits the generation-A baseline digest in **exactly two** modes: the
load-bearing A16 (satisfaction/binding under OD-1(a); supersession/delta under OD-1(b)) and a
non-satisfaction-named field with the delta (A12), keeping the non-satisfaction naming discipline for
every other occurrence; and `§5.3 A16 :474` specifies **disjoint** per-branch field sets selected by
an explicit discriminator. The contradiction MB-7 describes ("no admissible content specification")
is resolved: A16 now has an admissible specification on **both** paths. I verified the two field sets
are disjoint as enumerated and that `§5.5 :583–584`'s "every other occurrence … is inadmissible" rule
is coherent.

*Unmet sub-item (from R-D item 7 / O-2, **non-blocking but unresolved**):* the remediation did **not**
"either enumerate the §27-rule-4 bindings A16 relies on or stop citing them" —
`§5.5 :585` still cites them and they are not enumerated (and do not exist for A16; see §6(i)).
This is a citation defect feeding BLOCKER 1, not a return of MB-7's contradiction.

**Verdict: CLOSED** (with the unresolved §27-rule-4 citation recorded).

### NEW material defect (introduced/left by remediation generation 3) — A16 is a load-bearing, `S`-committed, self-selecting artifact that the design's own post-build integrity check and anchor set exclude, while `§8` claims that check catches the post-build-rewrite path

This is BLOCKER 1 + BLOCKER 2 below. It is **new in this revision's structure** in the sense that
A16 (absent at `44c33c4b`: R-C E-5 measured `0` occurrences vs `8` at `7be6105d`) is the artifact the
remediation elevated into the sole carrier of the B1/supersession discriminator and the sole input to
its new failure code; the remediation then added A7 and A17 to the post-build re-check set
(`§14.3 MB-5 :1447`) **without adding A16**, and asserted a `§27-rule-4` binding for A16 that does
not exist.

### Also recorded (non-blocking)

- **NB-R1** — `§5.5 :567` heading claims "machine-enforced where a failure code exists" while `§7
  :961` says Tier 0 introduces no code and `§3` finding 23 `:321` records the namespace check as
  unenforced.
- **NB-R2** — `§9`'s residual table is incomplete against `§3`'s own ACCEPTED findings 18, 20, 21,
  23 and defect D-5 (see A-15).
- **NB-R3** — `§5.5 :585` cites `§27` rule 4 for A16's content binding; that rule binds
  `execution_mode` only.
- **NB-R4** — `§6 :933` calls B1 "the strongest of the three" without noting that its subject A3 is
  producer-authored (A-6).

## 8. Mechanical regression searches

### 8.1 Class D — BASELINE SEMANTICS

**D-1 — does any live normative sentence still permit the recommended pair (OD-1(a) + OD-3/M1) to drop B1?**
`grep -n "supersed\|Supersed\|SUPERSED" <design>` → 24 hits; each read in context. **No.** The live
normative sentences are: `§5.7b :799–804` (retention: clause 1 "is **not** superseded, **not**
re-anchored, **not** replaced and **not** relaxed" under OD-1(a)); `:839–845` ("**An OD-3/M1 grant,
read on its own, does not authorize discarding B1.**"); `§10 OD-3 :1096–1098`, `:1113–1116`,
`:1120–1124`; `§7 :963`. All remaining hits are the OD-1(b) branch, §13/§14 history, or the corrected
M1/M2 text. → **MB-6's textual contradiction is genuinely removed.**

**D-2 — A16 uses the same field with opposite semantics?** `§5.3 :474` claims A16 "carries **no**
field whose meaning changes by branch", and the enumerated field sets are indeed disjoint. **But the
discriminator itself is producer-authored and unbound** (D-1/D-4 below), so the hazard is not
"same field, opposite meaning" but "**operator-selected branch**". → finding.

**D-3 — generation-local reproducibility substituted for baseline-relative identity?**
`grep -n "generation-local byte reproducibility"` → `:369`, `:814–816`, `:1114`, `:1569`. Every live
sentence makes it **strictly subordinate** to B1 and **never** an admissible clause-1 satisfier under
OD-1(a). → **closed in text.**

**D-4 — A16 excluded from the anchor set and the post-build re-check set while committed in `S`.**
`:416`/`:713` (committed) vs `:692` (anchored set) vs `:420`/`:743` (re-check set) vs `:475` (A17
contents) vs `:512–515` (§5.4 step 1). → **FINDING (material; BLOCKER 2).**

**D-5 — A17's declared contents exclude A16, making `a17_anchor_ref` dangling.** `§5.3 :475` +
R-C D-5 `R-C-…md:382`. → **FINDING (material; part of BLOCKER 1).**

### 8.2 Class E — SCOPE LEAKAGE

**E-1 — runtime/code behaviour quietly required by a design claiming Tier 0.**
`grep -n "New code\|no source change\|no new artifacts"` → `§7 :961` Tier 0 "New code: **none**";
`§5.7c :868–871` "Tier 0 does not require new code, but it is not 'no new artifacts.'" — consistent.
Tier 0 does require *procedures* (C7a/C7b/C7c) and *artifacts* (A1–A17), which the design states.
**No hidden runtime requirement found.** The only leakage-shaped item is the `§5.5 :567`
"machine-enforced" heading (NB-R1).

**E-2 — owner decision silently pre-selected.** `grep -n "Recommend:"` → all nine ODs carry explicit
`Recommend:` lines (`:1043`, `:1066`, `:1078`, `:1139`, `:1155`, `:1165`, `:1170`, `:1199`) and
`§14.3 :1516` states "It does **not** decide `OD-1`; both branches are made unambiguous, not chosen."
**No OD is silently pre-selected in the design's text.** The *mechanism* (A16's self-declared
reading) silently allows the operator to select the branch, which is BLOCKER 1, not a text-level
pre-selection.

**E-3 — spec or plan implicitly changed by wording only.** `§7 :961` Tier 0 "Authority change: none";
`:963` Tier 2 "**only if OD-1(b) is selected**"; `§10 OD-3 M2 :1104–1108` (plan revision 10 preserves
revision 9); `:1223–1225` (a narrow C² revision 7 **only** under OD-1(b) + the cross-environment
reading); `§14.4 :1537–1539` "The C² specification, the revision-9 plan, `CANONICAL_CONTRACTS.md`,
all runtime source, scripts, tests and schemas, and canonical `main` are unmodified by this
remediation." **Verified by me for the frozen tree:** `git diff 425d4b10 7be6105d -- src/ scripts/
tests/ schemas/ macos/` was empty per the prior closeout, and at `e241d4e` my own edit set is exactly
this one memo. **No leakage found.**

**E-4 — `§3` finding 23 vs `§5.5`.** `:321` "`run_id` uniqueness and S25 filename are **unenforced**
| F class 13 | **ACCEPTED**" vs `:569–570` "`GENERATION_NAMESPACE_REUSE` **fails closed** if the S24/S25
path already exists in Git history with different content". → **internal inconsistency (non-blocking).**

**E-5 — `§3` finding 21 orphaned.** `grep -n "EVIDENCE_REFERENCE_BINDING_VIOLATION"` → **one** hit,
`:319`. The accepted finding is never dispositioned, guarded, or carried into `§9`. → **orphaned
finding (non-blocking).**

### 8.3 Class B — PROVENANCE MISREPRESENTATION (security-relevant aspect)

**B-1 — a failed certification presented as passed on a security surface?** Literal `PASS`
occurrences: **18 on 12 lines** (`:72`, `:95`, `:1343`, `:1344`, `:1510`, `:1570`, `:1572`, `:1573`,
`:1577`, `:1578`, `:1580`, `:1583`). `§15 :1572–1583`'s corrected enumeration accounts for all of
them by role: negative statements (`:72`, `:1570`, and `:1344`'s quotation of §0), historical
quotations of other artifacts' results (`:95`, `:1343`), and the accounting paragraph plus the RD-6
row itself (`:1510`, `:1572`, `:1573`, `:1577`, `:1578`, `:1580`, `:1583`). **No `PASS` is claimed
for Gate 0, Stage B, the design, or any generation.** RD-6 is fixed and its enumeration is accurate.

**B-2 — overclaim of certification provenance?** `:16–21` carries the full chronological chain
including gen-2 `NOT_CERTIFIED` ×3, gen-2 remediation "**never independently certified**", the
2026-09-20 `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`, and this revision's
`NOT_CERTIFIED`; `:23–25`, `:46`, `:1323`, `:1547–1550`, `:1590–1593` all say so, and `:1592–1593`
"resolving a blocker is not certification, and this revision does not claim to have survived
anything". **MB-2 is fixed; no overclaim found.**

**B-3 — overclaim of protection?** `grep -n "protect"` → `:921` and `:934–935` explicitly forbid
describing generation B as V1-protected or allowlist-protected; `§6 :924–935` corrects the earlier
false "protected by C7a, C9 and the allowlist" claim; `R9`/`R10`/`OD-6`/`OD-9` disclose. **No
protection overclaim found.** The single soft reading is `§6 :933` ("the strongest of the three") —
recorded as NB-R4.

## 9. Was any security predicate relaxed by the remediation?

**No predicate text was relaxed.** I checked every predicate the task named and every one MB-6/MB-7
touched: C07/C13/C15/C12 (`§6 :889–914`, `OD-3 :1117`, `OD-8 :1180–1184`), the byte-identity
requirement (`§5.4 :555–563`, `§5.7b :806–816`), spec §28 (`:1213–1225`), §41 and §42
(`§6 :889–892`, `R1 :1022`), and the v3 ordered-walk predicate set / precedence / terminal sweep.
The remediation is **textually strengthening**: it restores clause 1 as a normative pass condition
(B1), adds `BASELINE_ANCHOR_NOT_APPLIED`, binds `SIGNING_ENTITLEMENTS_NOT_FROZEN` and
`RENDER_INPUT_NOT_FROZEN` at **both** C7a and C7c, adds the A1–A17 ownership/consumption table,
rebinds `EVIDENCE_NOT_RETAINED` to a positive path-provenance audit, and re-characterises M1 so it
cannot authorize supersession under OD-1(a). `§14.3 :1519–1521` states that B1, V1, V2, A14, A16 and
the scratch-copy procedure were **not** deleted, only re-specified — and I verified none of them is
absent from the document.

**The one qualification:** the *enforcement* of the single most important predicate (B1) is not
established, because its **arming discriminator is producer-authored and bound to nothing**, its
**carrier A16 is excluded from every post-build integrity comparison while `§8` claims that
comparison catches the post-build-rewrite path**, and its **only supersession guard (V2) is not
fireable at Tier 0**. Relaxing no predicate while making the key predicate's application
discretionary is, for a hostile operator, equivalent to dropping it.

## 10. `NOT_OBSERVED` register

- **The Tier-0 procedure was not executed.** C7a/C7b/C7c (scratch copy, `S` commit, post-build
  re-check) and the `stage-b-build-app.sh` build/sign path are **read as specification only**. A
  build/sign would have been a prohibited live Stage-B action; `NOT_OBSERVED`.
- **The exact full-form render digest `6de6d8dc…`** is `NOT_OBSERVED`; I reproduced only the
  **8-entry count** via an in-memory projection with synthetic roots (`c1a2c618…`).
- The baseline-measurement commit `9a76dcd443156fa663c80b4b412ac8f4fea02da1` and the historical
  (baseline-producing) `host-discovery.json` bytes, invocation and run-state roots — not re-resolved
  / not retained anywhere observable.
- The 1028-test suite and the `55 passed` v3 slice — not re-run (out of scope for a security lane).
- `codesign`/`swift build` internal network behaviour (R7) — not observed (network prohibited).
- Independent host/operator replay of the §5.4 proof (R3) — not performed.
- Whether the signed bundle can receive a durable tracked home (OD-9/R10) and whether V1 is
  authorizable at the target-safety-validator layer (OD-8) — owner decisions, not measurements.
- Whether a real generation-B run would in fact permit the A16 rewrite: I verified the
  **specification** excludes A16 from every post-build comparison; I did not execute a run.
- The sibling memos `RC2`, `RC4` and the new recertification `ledger.md` that the controller branch
  added after the freeze — **not read** (independence; they are not part of the frozen base and were
  not needed for any finding).
- Whether any other reader relied on the rejected prior RC3 lane's memo — the memo is not present in
  the frozen tree (`ls … | grep -i RC3` → none); `NOT_OBSERVED`.

**Register of things I did observe and that contradict a worry:**
`§15`'s `PASS` accounting is accurate; the design nowhere claims certification; the design nowhere
claims V1 or allowlist protection; `§5.7c`'s Tier-0 limitation is stated as measured and my source
read confirms it; NB-16's three byte streams are exactly right.

---

## 11. BLOCKERS

### BLOCKER 1 (material) — A16's `od_1_reading` is producer-authored and bound to nothing, and its only consumer checks only A16's self-consistency, so a widened generation B can be recorded as an owner-superseded non-widened generation with no code and no C7c row firing

**Files/lines.**
- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md:474` — A16 defined
  as the load-bearing record whose content is "**path-typed by the recorded `od_1_reading`**", with
  `od_1_reading = "b"` selecting the supersession branch.
- `:586` — "its recorded `od_1_reading` must agree with the disposition and result it carries"
  (an **internal** consistency obligation only).
- `:585` — "its content is bound by the **§27-rule-4 bindings**" — unsupported: `spec
  docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md:1135–1137`
  binds `execution_mode` across seven named surfaces and never mentions A16; `grep -c "load-bearing"
  <spec>` → `0`.
- `:828–837` — the "fail-closed rule" is entirely discriminated by that same self-declared field.
- `:747` — B1's C7c row applies "**(when the recorded `od_1_reading` is `(a)`)**".
- `:748` — `BASELINE_ANCHOR_NOT_APPLIED` **passes** on "the reading is `(b)` and A16 carries a
  complete supersession record with its delta".
- `:1001` — `BASELINE_ANCHOR_NOT_APPLIED` fires only when the reading is already `(a)`.
- `:1014` — `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (V2) "**declared but not step-bound and not
  fireable at Tier 0**"; `:962` places V2's implementation at Tier 1; `:449` labels it "(V2, Tier 1)".
- `:475` — A17's declared `baseline_predicate_binding` (the OD-1 path read) — consumed nowhere.
- `:474` — A16's `a17_anchor_ref` — consumed nowhere, and dangling: A17 records only
  `{A1, A2, A7, A14, A15}` (`:475`), while its source definition (R-C D-5, `R-C-…md:382`) says it
  "fixes A16's own digest".

**Why material.** By the design's own words B1 is the **only** detector of baseline-relative
read-path widening ("a new generation could be perfectly reproducible from its own frozen inputs
while granting strictly broader read scope", `:818–821`). The remediation's stated closure of MB-6
("`OD-1(a)` + `OD-3/M1` cannot be read as authority to discard B1", `:1448`) rests on
`BASELINE_ANCHOR_NOT_APPLIED`; but that predicate's *input* is written by the party it is meant to
police, and the design provides **no** binding from `od_1_reading` to the owner's OD-1 selection. This
is a real, demonstrable weakening, not a stylistic preference: the abuse path below produces exactly
the artifact §6 declares must never be accepted ("must not be recorded, described or accepted as
satisfying Step D clause 1 in place of B1", `:814–816`).

**Abuse path (concrete, step by step).** Owner selects OD-1(a) → C7b: write A16 pre-build with
`od_1_reading = "b"`, `step_d_clause_1_disposition = "SUPERSEDED_BY_OWNER_AUTHORIZATION"`, a
fabricated `owner_authorization_ref`, `superseded_value = c6e5d058…`, `replacement_value` = the
widened digest, `historical_value_retained = true`, `owner_visible_delta` describing the widening →
build the widened generation B → C7c: B1's row does not fire (`:747`), `BASELINE_ANCHOR_NOT_APPLIED`
passes the `(b)` branch (`:748`), V2 does not exist (`:1014`) → generation B is accepted, is
locally byte-reproducible (§5.4 passes), and can be described as reproducible and non-widened.

**Evidence.** All line citations above are from the frozen design blob
`1454b4649872905ef49d12191ddfaf6e96d0481d`; the spec citation is from the frozen spec blob
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; consumer-absence was established by
`grep -n "a17_anchor_ref" <design>` → 1 hit (`:474`) and `grep -n "baseline_predicate_binding"
<design>` → 1 hit (`:475`); V2's absence from code by `grep -rn "BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA" src/ scripts/` → no hit.

### BLOCKER 2 (material) — A16 is committed in `S` but excluded from the anchored set, from C7c's post-build re-check set and from §5.4 step 1, while `§8` claims the post-build-rewrite path is caught; therefore A16's pre-build fields can be rewritten post-build undetected

**Files/lines.**
- `:416` (C7b) — commits "… A14, A15, **A16(pre-build)**, A17 …" as one commit `S`; `:713` repeats it.
- `:692` — "The anchored set is **A1, A2, A7, A14, A15 — and A17 itself**." (A16 absent)
- `:420` (C7c) — "For each anchored artifact X in `{A1, A2, A7, A14, A15}` **and A17 itself**"
  (A16 absent); `:743` is the identical §5.7.3 row.
- `:512–515` (§5.4 step 1) — verifies "A1, A2, A7, A14, A15, and A17's own bytes read from `S`"
  (A16 absent).
- `:475` — A17 records no A16 digest.
- `:999` (§8) — `FROZEN_EVIDENCE_MUTATED_BY_BUILD` "… an anchored artifact (A1, A2, A7, A14, A15 or
  A17) differs from its bytes in the pre-build anchor commit `S` — the original overwrite defect
  **and** the post-build-rewrite path, **both caught**".
- `:1447` (§14.3 MB-5) — the remediation's own claim that it closed the anchored-but-inert class for
  A7: "… so A7 is no longer anchored-but-inert".

**Why material.** A16 is the artifact whose **pre-build** content selects whether the sole
baseline-relative anti-widening predicate is armed (BLOCKER 1). The design commits that content
pre-build precisely so a post-build rewrite can be detected (§5.7.2's whole rationale), then omits it
from every post-build comparison and asserts coverage it does not have. A certifier applying `§8`'s
own claim would certify a package in which A16 was rewritten after the build. This is the identical
defect class as MB-5, which this revision claims to have closed; the remediation added A7 and A17 to
the re-check set and left A16 out.

**Abuse path (concrete, step by step).** C7b: record A16's pre-build portion honestly with
`od_1_reading = "a"` (so the frozen candidate `S` looks correct and a later audit of `S` shows the
intended reading) → C9/C9a/C9b produce a **widened** bundle; B1 would fail at C7c → before C7c,
rewrite A16's **pre-build** portion to `od_1_reading = "b"` + a complete supersession record → C7c:
no row compares A16 against `S`, so `FROZEN_EVIDENCE_MUTATED_BY_BUILD` does not fire; B1's row is
skipped (`(b)`); `BASELINE_ANCHOR_NOT_APPLIED` passes the `(b)` branch → C12 commits `E` (whose direct
parent rule `S→E` is satisfied) containing A11's `package_digests` (authored after the rewrite) and
the rewritten A16 → the widened generation B is accepted and the rewrite is invisible to every
predicate in the design.

**Evidence.** Line citations from the same frozen design blob; the re-check set was independently
enumerated with
`sed -n '420p;475p;692p;743p' <design>` (see §8.1 D-4/D-5) and the `S`-commit membership with
`sed -n '416p;713p' <design>`.

### Blocker summary

Both blockers share one root cause — **A16 is the sole carrier of the B1/supersession discriminator
and it is both self-authored and unverified** — and each has an independent, fully executable abuse
path. Either one alone is sufficient for `NOT_CERTIFIED`.

**Not raised as blockers (recorded for the parent's union):** NB-R1 (`§5.5 :567` "machine-enforced"
heading vs `§7 :961`/`§3 :321`), NB-R2 (incomplete residual table: findings 18, 20, 21, 23, D-5),
NB-R3 (`§5.5 :585` unsupported `§27`-rule-4 citation), NB-R4 (`§6 :933` "strongest of the three"
without the A3-provenance qualifier), A-6 (A3's producer-authorship — disclosed at R1 class level and
routed to V1/OD-8), A-10 (R10/OD-9 — disclosed and routed).

---

## 12. Verdict

**`NOT_CERTIFIED`**

The remediation is a genuine and substantial improvement, and much of it survives hostile scrutiny:
key-level entitlement widening is structurally impossible on the governed build path; the signed
bytes are bound to the frozen render by a forced re-derivation that genuinely closes the historical
overwrite defect; renderer output and codesign extraction are kept distinct and NB-16's byte streams
are exactly right; byte identity is not downgraded to semantic equality anywhere; generation A is not
laundered; the baseline constant is not silently replaced; OD-3/M1 can no longer be read as authority
to drop clause 1; MB-7's contradiction is resolved; V1's missing host surface, the unimplemented
allowlist closure, the Tier-0 absence of `O_EXCL`/`set -C`, the pre-existing-bundle destruction
hazard, the bundle's missing durable home, and the incomplete residual set are all disclosed
honestly; and the design nowhere claims certification, V1 protection or allowlist protection.

It nevertheless fails security certification because the remediation's central new control —
`BASELINE_ANCHOR_NOT_APPLIED` consuming A16 as the B1/supersession discriminator — is not a control at
all:

1. **BLOCKER 1** — A16's `od_1_reading` is producer-authored and bound to nothing (the declared
   `baseline_predicate_binding`/`a17_anchor_ref` cross-binding is consumed nowhere and the
   `§27-rule-4` citation is unsupported), and V2 is not fireable at Tier 0, so an operator can record
   the weaker branch with a fabricated owner reference and drop B1 with nothing firing.
2. **BLOCKER 2** — A16 is committed in `S` but excluded from the anchored set, from C7c's post-build
   re-check set and from §5.4 step 1, while `§8` claims the post-build-rewrite path is caught, so
   A16's pre-build fields can be rewritten post-build undetected.

**MB-7: CLOSED. MB-6: PARTIALLY_CLOSED** (its textual contradiction is removed, but the security
outcome it exists to prevent is still reachable). **NEW material defect: A16 as an unbound,
unverified, self-selecting discriminator** — both blockers above.

**No security predicate was relaxed by this remediation** (textually it is a strengthening
revision); the defect is that the strengthened predicate's enforcement is discretionary and
unprotected.

**Independence and compliance.** No nested delegation. No network activity, no `git fetch`, no curl,
no live Stage-B probe, no build, no sign, no entitlement/signing change, no model download, no
dependency install, no protected media, no destructive git, no edit to any tracked file other than
this memo. The single local `codesign -d --entitlements :-` invocation and the single in-memory
`render()` call were read-only; all scratch output went to `/tmp/rc3r-meas/`. No sibling lane's
conclusion was assumed; every claim above cites a file line, a git object, or a command with its
observed output.

---

### Memo commit

Committed on branch
`agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC3R-security-adversarial-nonweakening`
as the only changed path:
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC3R-security-adversarial-nonweakening.md`.
