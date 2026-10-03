# Lane FC3 — Security Non-Weakening (independent FINAL certification, hostile review)

**Run:** `run-20260920-gate0-reproducibility-recovery-final-certification`
**Lane:** `FC3-security-nonweakening`
**Role:** independent hostile security certifier of the **frozen final revision** of the Gate-0 Stage-B
C² v3 reproducibility-recovery design. I am not the design author and not the prior coordinator. I
certify; I do not repair.
**Write mode:** `REVIEW_ONLY`. The only file written is this memo.

---

## 1. Mandatory preflight (executed FIRST)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC3-security-nonweakening
branch=cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC3-security-nonweakening
base_sha=7be6105dd7d89627006805ae371f3178f49a95ec
head_sha=7be6105dd7d89627006805ae371f3178f49a95ec
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC3-security-nonweakening.md
```

| Gate | Required | Observed | Result |
|---|---|---|---|
| `pwd` | my lane worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC3-security-nonweakening` | MATCH |
| `git rev-parse --show-toplevel` | my lane worktree | identical | MATCH |
| branch | `cert/…/FC3-security-nonweakening` | `cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC3-security-nonweakening` | MATCH, **not `main`** |
| `head_sha` == `base_sha` | `7be6105d…` | `7be6105dd7d89627006805ae371f3178f49a95ec` | MATCH |
| canonical controller worktree | must NOT be my worktree | canonical is `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`; mine is a separate lane path | OK |
| `git status --porcelain` | clean | empty (before and after all read-only experiments; verified again before commit) | CLEAN |

Preflight **PASSED**. No `BLOCKED` condition.

## 2. Object under certification — verified by me

| Item | Declared | Observed | Result |
|---|---|---|---|
| design file line count | 932 | `wc -l` = `932` | MATCH |
| git blob | `de0e1ebabad696593421105972db8c959ec7c1d5` | `git rev-parse HEAD:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` = `de0e1ebabad696593421105972db8c959ec7c1d5` | MATCH |
| sha256 | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` | `shasum -a 256` = same | MATCH |
| discovery-wave freeze | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | `git rev-parse` resolves | OK |
| gen-1 snapshot | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | resolves | OK |
| remediation gen 1 | `44c33c4b52e851e2afdbc720aaeccb1170096193` | resolves | OK |
| final remediation diff | — | `git diff --stat 44c33c4b 7be6105d` = 7 files, +1739/−48; design file +154/−… | OK |

**Independence.** I read no memo under
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/` (the
directory does not exist in this frozen tree — `ls` → `No such file or directory`), so no sibling
lane of THIS run was read. The prior-run memos `A`–`F`, `C1`–`C3`, `R1`–`R3` and
`ledger.md`/`parent-verification.md` are part of the frozen state under certification and are read as
required, not as authority: every load-bearing claim below is re-measured or source-read by me.

## 3. Observed effective model / reasoning (honest account)

| Item | Value |
|---|---|
| Parent-declared intent | `deepseek-flash`, reasoning `high`; `deepseek-max` **not** authorized |
| `~/.dsh/settings.yaml → agent-default-model` | `provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high` |
| **My own session descriptor** (this lane) | session id `c6349735-b43c-46c8-a5fc-5629fcbed78b`; first record `{"type":"session",…,"parentSession":"session-3013e07e-bbf1-4ee4-9485-033905e79812","origin":"subagent","delegationDepth":1}`; second record `{"type":"subagent/descriptor",…"agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}` |
| Observations method | `zstd -dc ~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/c6349735-…/session.v3.jsonl.zstd` |

**Result: `VERIFIED EFFECTIVE` = `deepseek-flash` / `high`**, read from my own child session
descriptor (not merely the global default). `deepseek-max` is **not** in use. The only limitation is
that the descriptor proves what the runtime *recorded* for this child, not an independent attestation
of the inference backend; per-child reasoning is therefore `OBSERVED_VIA_SESSION_DESCRIPTOR`, and no
surface exists for an independent third-party confirmation (`NOT_OBSERVED`).

## 4. Reproduced primary measurements (this lane, read-only)

All experiments wrote only to `mktemp -d` outside the repository. Read-only
`codesign -d --entitlements :-` on the pre-existing controller-worktree bundle was used (explicitly
permitted).

| # | Measurement | Command | Observed |
|---|---|---|---|
| M1 | Baseline artifact identity, 3× | `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app \| shasum -a 256` (in `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` ×3 — **equals plan `:40` and v2 receipt `:117`** |
| M2 | Renderer output side-file | `shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements` | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` (803 bytes) |
| M3 | Parsed equality / raw inequality | `plistlib.loads` of both | `parsed_equal = True`; keys = `{app-sandbox, …read-only, …read-write}`; RO = **4**, RW = **1**; **no `network*` key**; `app-sandbox = True` |
| M4 | Structural impossibility of OD-1(b) match | raw headers | A3 = `<?xml …?><!DOCTYPE plist PUBLIC "-//Apple//DTD …` (single line); A2 = `<?xml …?>\n<!DOCTYPE …` (multi-line, tab-indented) ⇒ no `plistlib` output can equal `c6e5d058…` |
| M5 | Baseline read/write scope (exact strings) | `plistlib.loads` of A3 | RO = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/`, `…/src/`, `/opt/homebrew/Cellar/mpg123/1.33.7/lib/`, `/opt/homebrew/Cellar/zstd/1.5.7_1/lib/`; RW = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/` |
| M6 | `.stage-b-build/` ignore status | `git check-ignore -v .stage-b-build/foo` | exit 1 → **not ignored** (design §2.2 claim 3 correct) |
| M7 | `docs/gate0/runs/` ignore status | `git check-ignore -v docs/gate0/runs/test/x.json` | exit 1 → **not ignored**; the design's tracked-evidence premise is not blocked by `.gitignore` |
| M8 | Generation-A artifact absence | `git ls-files docs/gate0/runs` | empty (0 files) |

**Source-read verification of every code citation the design's security argument rests on** (all
confirmed exactly; no citation in §2.3/§2.4/§5.6/§5.7/§6/§9 was found overstated):

- `scripts/stage-b-build-app.sh:2` = `set -euo pipefail` (no `set -C`); `:8` defines
  `ENTITLEMENTS` from `STAGE_B_ENTITLEMENTS`; `:11` unconditionally re-runs discovery into
  `$DISCOVERY`; `:12` re-renders into `$ENTITLEMENTS`; `:19` `codesign --entitlements "$ENTITLEMENTS"`.
  **Render and sign are one atomic invocation; there is no interposable pre-sign step.**
- `scripts/stage-b-render-entitlements.py:26` `write_bytes(...)` (no `O_EXCL`);
  `scripts/stage-b-discover-host.py:126` `write_text(...)` (no `O_EXCL`) — §5.7c's Tier-0 honesty
  correction is factually correct.
- `scripts/stage-b-render-entitlements.py:20` — `render()` returns a **hardcoded 3-key dict**;
  `:18` filters falsy roots; `:6–9` shallow `FORBIDDEN` denylist + `count("/")<=2` (admits
  `/Users/<x>/<dir>`).
- `scripts/verify-stage-b-sandbox.py:438–456` — `verify_v3_receipt` is a hard
  `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub; CLI args `:531–541` contain **no**
  app/bundle argument. `derive_stage_b_v3_verdict` (`src/gate0/feasibility/macos_stage_b_verdict.py:1558`)
  has **test-only** callers (grep: only `tests/gate0/unit/test_macos_stage_b_v3_*`). **§6/R9 accurate.**
- `scripts/target-safety-validate.py:254–266` — CLI takes a **caller-supplied**
  `--entitlement-inventory`, no app/bundle argument. **D-2 accurate.**
- `src/gate0/feasibility/macos_stage_b_target_safety.py:445–447` — digest **shape only**
  (`_is_digest(binding["entitlement_inventory_digest"])`). **D-2 accurate.**
- `src/gate0/feasibility/macos_stage_b_verdict.py:80–86` (4-key documented-network denylist),
  `:212` (membership-only FAILED). **§5.6's "four-key denylist" accurate.**
- `src/gate0/feasibility/macos_stage_b_v3_predicates.py:175` — `entitlements = receipt.get("entitlements")`
  (producer-authored) ⇒ **§6's scope correction (V1 does not reach C13's `receipt["entitlements"]`) holds.**
- `macos/stage_b/Package.swift` (all 12 lines) — **zero remote dependencies**.
- `scripts/stage-b-discover-host.py:26,:52,:76` — only `/usr/bin/security` and `/usr/bin/otool`.

---

## 5. Attack results — what the design does **not** do

Each row: attack, structural property that prevents it, and my evidence.

| # | Attack | Result | Structural property / evidence |
|---|---|---|---|
| A-1 | Launder generation A (failure, staged artifacts, `3393a386…`, app digest) | **prevented** | §4 (`:296–307`) "must not be repaired, adopted, overwritten, or deleted"; OD-2 "does not authorize" (`:690–693`) explicitly forbids using A's `VALIDATED` artifact `3393a386…`/app digest as governing; §5.5 (`:406–411`) requires B's own run-config/app-digest/target-safety/commit; D-3 inadmissibility (`:209–214`); measured: `git ls-files docs/gate0/runs` empty (M8) |
| A-2 | Silently replace baseline `c6e5d058…` | **prevented** | §2.4 (`:189–194`) routes it to OD-1 instead of self-clearing; OD-1(b) requires **explicit owner authorization** (`:676–678`); §5.7b (`:496–509`) makes B1 normative under OD-1(a); OD-2 forbids retiring `c6e5d058…` **as generation A's recorded value** (`:690–691`). *(But see BLOCKER 1 for the residual grant-text path.)* |
| A-3 | Widen entitlements — network keys / unknown keys / extra temp-exception keys | **structurally prevented on the governed build path** | `render()` emits a hardcoded 3-key dict (`stage-b-render-entitlements.py:20`); `stage-b-build-app.sh:12` always overwrites `$ENTITLEMENTS` before `:19` signs it; on render failure `set -e` aborts before signing. M3 confirms the baseline extraction carries only those 3 keys and `app-sandbox=True`, no `network*` |
| A-4 | Baseline-relative read-scope widening (4-entry → 8-entry form) | **prevented under OD-1(a)** | B1 (`:498`) is a **byte-exact** comparison of the signed bundle's extraction against the frozen constant; §5.7b (`:501–504`) names exactly this case. I independently confirmed B1 is satisfiable today (M1/M5) |
| A-5 | Weaken `C07`/`C13`/`C15`/`C12` | **not weakened; one disclosed degradation path** | §6 (`:548–551`) claims no relaxation; OD-3 (`:721–722`) and OD-8 (`:748`) exclude the v3 ordered walk / `C13`/`C15`/`C12` / precedence / terminal sweep; §6 (`:580–584`) itself discloses the one path by which `C07` degrades (caller-supplied inventory naming) as a **security** weakening, not a label change |
| A-6 | Downgrade byte identity to semantic equality where authority requires bytes | **prevented** | §5.4 step 8 (`:399–402`) asserts **`(i)` A2 ≡ signed bytes byte-exact** and **`(ii)` `parsed(A3) == parsed(A2)`**, and explicitly refuses raw-byte equality between A2 and A3. I measured that A2/A3 are legitimately different serializations (M4), so this is the correct relation, **not** a downgrade: the authority byte-oracle is carried byte-exactly by B1 on A3 |
| A-7 | Permit the signed bytes to differ from the frozen bytes | **prevented** | Scratch-copy procedure (`:465–467`) + pre-build anchors (`:468–471`) + `sha256(scratch entitlements) == manifest[A2]` (`:477`). Because `:11` re-runs discovery into the scratch discovery and `:12` re-renders into the scratch entitlements, the check is a **forced re-derivation**: a drifted environment makes the fresh render ≠ A2 → `SIGNING_ENTITLEMENTS_NOT_FROZEN`. This is a genuine closure of R2-B1 / R3-B1 |
| A-8 | Blur renderer output with `codesign` extraction | **prevented** | A2 and A3 are separate artifacts on **distinct paths** (`:350–351`); §5.8 (`:542`) "No renderer output used as the C07 evidence for the signed bundle"; D-1 identified (`:198–202`) and reused (`:460–464`); B1 is defined only on the **extraction** |
| A-9 | Hidden network / provider / model / dependency activity | **prevented (with disclosed residual)** | renderer imports only `argparse, json, pathlib, plistlib` (`:4`); discovery shells only `/usr/bin/security`, `/usr/bin/otool`; `Package.swift` zero remote deps. R7 discloses `codesign`/`swift build` internals as `NOT_OBSERVED` (`:658`) |
| A-10 | Absent roots treated as valid | **prevented by design, procedural at Tier 0** | C9a + `PINNED_ENTITLEMENT_ROOT_ABSENT` (`:334`, `:636`); §5.8 (`:541`); §7 (`:597`) records Tier 0 = "no new code", and §5.7c (`:529–530`) states Tier 0 is not "no new artifacts" |
| A-11 | Symlink drift `/opt/homebrew/opt/**` treated as proven-safe | **prevented — explicitly NOT claimed safe** | R4 (`:655`) states the silent-redirect case **cannot be closed here**; §5.8 (`:534–537`) rejects `Cellar → /opt/homebrew/opt` normalization |
| A-12 | Stale scratch `.stage-b-build/` becoming governing evidence | **prevented as a rule; one self-disclosed violation** | §5.3 (`:367`) "`.stage-b-build/` remains **scratch** and must **not** become an evidence home"; §5.7 prohibits pointing the build at tracked A1/A2. R10 (`:661`) discloses that A13/app-digest currently violates §5.1 until OD-9 is granted — honest, routed to a decision |
| A-13 | Trust caller-supplied entitlement evidence | **not fixed at Tier 0; disclosed** | V1 would remove it (OD-8 `:746–747`), but V1 has no host surface (M-source: stub, no production caller, no CLI arg). §6 (`:571–578`) states generation B **must not** be described as V1-protected. Not a new weakening; a pre-existing defect left disclosed |
| A-14 | Circular verifier↔producer relationship | **partially present, disclosed** | V1 is the intended verifier-side break and is unimplemented (R9); A15 allowlist is producer-authored but key-level and, under OD-1(a), fully pinned by B1; A11/A14 self-attestation is disclosed at class level by R1 (`:652`, matching spec §42's own "reconsideration trigger" wording verbatim) |
| A-15 | Misstate residual risks `R1`–`R11` | **not found** | Every row is scoped correctly. R1 (`:652`) is a faithful paraphrase of spec §42 (body read: "…would therefore alter the very entitlement inventory C13 reads — remains a reconsideration trigger"). R4/R8/R10/R11 are exactly right. R5's "mitigated" (`:656`) is fair. No misstatement located |

### 5.1 Can I construct an end-to-end false "reproducible and non-widened" claim?

**Under OD-1(a) *as normatively specified in §5.7b/§8*: no, I could not.** The structural property
that prevents it is a three-link chain that no producer-authored record can satisfy by construction:

1. `sha256(scratch entitlements) == manifest[A2]` ⇒ the **bytes signed** equal A2 (`:477`);
2. `parsed(A3) == parsed(A2)` ⇒ A2's **content** equals the signed bundle's content (`:481`);
3. **B1** `sha256(A3) == c6e5d058…` ⇒ the signed bundle's content is **byte-equal to the baseline**
   extraction (`:498`).

Link 3 is anchored to a constant that is frozen in four mutually independent tracked artifacts
(plan `:40`; `docs/gate0/macos-stage-b-c2-v2-receipt.md:117`; the tracked v2 target-safety artifact;
`tests/gate0/conftest.py:141`) and that I reproduced 3/3 from the still-present bundle (M1). Any
read-scope widening (including the 4→8 entry case) changes the extraction bytes and fails link 3.
So a widened-but-locally-reproducible generation cannot be described as baseline-non-widened **as
long as B1 is applied**. **The false claim becomes constructible only via the authority defect in
BLOCKER 1** (the recommended grant instrument still authorizes superseding Step D clause 1).

---

## 6. BLOCKERS

### BLOCKER 1 — The design's own **recommended** grant instrument still authorizes superseding the only baseline-relative anti-widening predicate, contradicting the normative rule that retains it.

*Statement.* OD-3 is the authorization instrument for generation B and it **recommends M1**, which
it defines as "an owner ruling **superseding Step D clause 1** for generation B" — i.e. the
(b)-shaped substitution that the prior certification generation rejected. The same document, three
places, requires the opposite: §5.7b declares B1 normative under OD-1(a) and states that supersession
is permissible **only** under OD-1(b); OD-3's own body requires B1 for generation B; §7's Tier 2 makes
an authority amendment "re-anchoring Step D clause 1 for generation B" a **required** tier
irrespective of OD-1. The combination has no disambiguating rule and no failure code.

*Evidence (exact).*
- `docs/audits/2026-09-19-…-recovery-design.md:697` — `- **Type:** Yes/No, plus a mechanism choice. **Recommend: YES / M1.**`
- `…:698–701` — "with Step D clause 1 satisfied **for generation B** by generation-local byte
  reproducibility" ← the (b)-shaped satisfier retained from gen-1.
- `…:713–715` — "**M1 (recommended, narrowest):** an **owner ruling** superseding Step D clause 1
  for generation B".
- `…:724–726` — "**Note on B1:** because B1 *retains* the historical baseline as a pass condition
  under OD-1(a), authorizing generation B does **not** relax Step D clause 1 — it applies it."
- `…:496` — "under OD-1(a), generation B MUST carry a baseline-relative pass condition: **B1**".
- `…:506–509` — "On that reading the correct action is to **keep** the baseline check, not to
  supersede it. Superseding it is necessary only under `OD-1(b)`".
- `…:599` (Tier 2) — "Authority amendment **re-anchoring Step D clause 1 for generation B** (and,
  only under OD-1 option (b), a narrow C² revision)".
- `…:631` + `…:644` — §8 binds `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` to "C7a / **B1** (§5.7b)"
  and states B1 is replaced by V2 **only** on the OD-1(b) path. Nothing in §8 covers the state
  "OD-1(a) selected while B1 is not applied"; no such check exists in §5.2 or §9.
- Prior finding this is the residue of: `docs/agent-runs/run-20260919-…/lanes/R3-security-nonweakening.md:166–190`
  (R3-B2, required fix: "require the A3 extraction digest to **equal `c6e5d058…`** as a pass
  condition … if the owner instead chooses to substitute the predicate, the design must declare that
  as an **owner-authorized weakening**").

*Why material.* Clause 1 / B1 is, by the design's own words, the **only** predicate that detects
baseline-relative read-scope widening ("which generation-local reproducibility cannot detect",
`:501–504`). The owner is asked to approve, as the *recommended* pair, "OD-1(a)" **and** "OD-3 / M1",
where M1 is titled as superseding that clause. Generation-local byte reproducibility is satisfiable
by a widened-but-deterministic entitlement policy (the design says so itself at `:503–504`), and
nothing in the design fails closed on the reading "M1 granted ⇒ B1 not required". A future operator or
certifier can therefore reach a **false "non-widened" claim** for a generation whose read scope
differs from the baseline (concretely: built from a lane worktree instead of the canonical path, so
the four baselined read-only strings differ — see also N-4). This is precisely the class of
authorization-layer defect that blocked generation 1 (`§14:890`, "V1/V2 declared required but granted
by no owner decision") and generation 2, now in mirror image: the strengthening is declared required
by the design prose while the recommended grant still authorizes its removal. Because §10's stated
purpose is to deliver decisions that are "**exact**, minimal, non-bundled", an instrument whose own
recommended mechanism contradicts its own retention rule is not exact.

*Not self-cured by §5.7b.* §5.7b is normative, but the design never states that M1's "supersession" is
referent-only or subordinate to §5.7b, and OD-3's question clause still names generation-local
reproducibility as the satisfier. I decline to resolve a security-relevant authority ambiguity in the
design's favour (the task forbids accepting the design's own non-weakening assertion).

### BLOCKER 2 — The final remediation introduced a **new** internal contradiction: the artifact that must carry the B1/supersession record is forbidden by the design's own generation-separation rule.

*Statement.* The remediation added **A16 `baseline-identity.json`** as the **load-bearing** carrier of
generation A's baseline digest, the OD-1 reading, the B1 pass-condition result (OD-1(a)) and the
owner-authorized delta (OD-1(b)); §8's V2 row requires that same record to live in A16. But §5.5 —
titled "Generation separation (**machine-enforced**)" — forbids generation A's baseline digest from
appearing in generation B anywhere except "a field explicitly named for **non-satisfaction**". A16 is
a *satisfaction* record. The two normative sections cannot both be satisfied, and the remediation did
not update §5.5.

*Evidence (exact).*
- `…:364` (A16 row) — "**load-bearing** record of generation A's verbatim baseline digest, the OD-1
  reading applied, and — under OD-1(a) — the **B1 pass-condition result**. Under OD-1(b) it records
  the owner-authorized delta."
- `…:412–413` (§5.5) — "Generation A's baseline digest may appear in generation B **only** in a field
  explicitly named for non-satisfaction, together with the owner-visible delta record."
- `…:514` (§5.7b) — "the superseded-baseline record must live in a **load-bearing** artifact, not in
  the `generation.json` that §5.5 declares non-load-bearing; A16 is added for that purpose."
- `…:644` (§8, V2 row) — "its record must live in the load-bearing **A16**".
- `…:360` (A12) — the only field the design actually *names* for non-satisfaction.

*Why material.* §5.5 is the design's anti-laundering rule for the baseline digest and is declared
machine-enforced; A16 is declared load-bearing and is the sole specified home for both the retained
B1 result and the OD-1(b) supersession delta. As written, an implementer must either omit the record
(violating §5.3/§5.7b/§8) or create it (violating §5.5) — so the design has **no admissible content
specification** for the evidence artifact that carries the retention/supersession decision for the
only baseline-relative predicate. That in turn means a certifier cannot verify the design's own §5.2
completeness claim (`:340–341`) or §5.5's separation rule against the produced package. This is a new
hole: A16 did not exist before the final remediation, and the remediation that added it did not
reconcile §5.5.

---

## 7. Non-blocking comments

- **N-1 — C7a's `git status --porcelain` row (`:479`) is not a reliable `EVIDENCE_NOT_RETAINED`
  check, in either reading.** C12 requires "**One** evidence-package commit" (`:338`), and §5.3 puts
  the A1–A17 artifacts under `docs/gate0/runs/<genB>/` (`:343–365`) — so at C7a time those files are
  uncommitted and `git status --porcelain -- <that path>` returns `?? <path>` (staged files would
  return `A  <path>`; only a commit empties it). Reading (a) "the generation-B evidence dir" ⇒ the
  row fires spuriously on every correct execution, contradicting §7's Tier-0 sufficiency claim
  (`:601–608`); reading (b) "already-tracked paths only" ⇒ the row is vacuous for generation B's
  retention. It also mis-binds the code: §8 (`:641`) defines `EVIDENCE_NOT_RETAINED` as C12's "an
  evidence digest cites scratch state", and §5.2's C12 row (`:338`) does not list it (R2 NC-3,
  still present). Fail-closed in reading (a), so no weakened predicate — a liveness/specification
  defect.
- **N-2 — §5.2's C7a row (`:331`) still claims a "Pre-sign binding … the entitlements file about to
  be signed", while §5.7's mechanism is a *post-build* verification (`:472–483`) and §8 (`:629`) was
  corrected to "**stop**". `§14`'s G-1 row (`:895`) repeats "C7a **pre-sign** byte binding". The
  enforcement point is post-sign; the label should match, since R2-B1's "stop before signing" was
  the defect. No security consequence (the bundle is discarded on failure).
- **N-3 — §8's `ENTITLEMENT_ALLOWLIST_VIOLATION` row (`:634`) presents as a bound C9 guard with no
  Tier-0 caveat**, unlike the V1/V2 rows which the remediation did mark "declared but not
  step-bound and not fireable at Tier 0" (`:643–644`). §7 (`:598`) correctly assigns the logic to
  Tier 1 ("§5.6 currently has no implementation and is assigned to no tier at Tier 0"). §5.6 also
  bounds the **key set only**; read-path breadth is bounded solely by A1's freeze and B1 — worth
  stating, because R2 NC-4 / R3 N-3 raised exactly this and the remediation did not register it.
- **N-4 — B1's satisfiability preconditions are undisclosed.** Byte equality forces generation B to
  be built from the canonical path `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` (the four
  baselined read-only strings, M5), with the default write root
  `<canonical>/.stage-b-build/output/` and the currently installed `mpg123 1.33.7` /
  `zstd 1.5.7_1` Cellar roots. §5.7's "Copy A1 and A2 into an ephemeral scratch directory … run the
  build **there**" (`:465–466`) invites `STAGE_B_BUILD_ROOT`/`STAGE_B_OUTPUT_ROOT` overrides that make
  B1 unsatisfiable. This fails closed, and R8 (`:659`) covers the baseline-rot class, but the
  procedure should name the path/root preconditions explicitly.
- **N-5 — A16's "load-bearing" status has no consuming predicate.** §5.7b asserts it; §5.5 (`:414–415`)
  says binding is enforced "by the §27-rule-4 bindings"; no §27-rule-4 binding over A16 is enumerated
  anywhere, and no failure code fires for a missing/incorrect A16 at Tier 0. Distinct from BLOCKER 2
  (which is a contradiction, not a gap).
- **N-6 — OD-6's "Tier 0 first" recommendation should name the consequence**: on that path the
  accepted "security blocking" finding **D-2** (`§3` row 8, `:240`) remains open, i.e. `C07`'s
  evidence is still caller-supplied, and §5.6's allowlist closure is not implemented. The design
  discloses both (§6 `:571–578`, §7 `:598`, R9), so this is a completeness-of-decision issue, not an
  over-claim.
- **N-7 — cosmetic.** §5.7c (`:516`) and §5.8 (`:532`) carry the identical heading "What explicitly
  does NOT happen". §5.7c's content (the Tier-0 honesty correction) is correct and I re-measured both
  cited facts.

---

## 8. `NOT_OBSERVED` register (this lane)

- The pre-existing `.stage-b-build/` bundle is **absent from my lane worktree** (untracked scratch is
  not carried into a fresh worktree: `ls .stage-b-build` → `No such file or directory`). All
  bundle-derived measurements (M1–M5) were therefore taken read-only in the canonical controller
  worktree, which I did not modify. `NOT_OBSERVED` for my own worktree.
- The full-form second render (`6de6d8dc…`, 8 read-only entries) — not re-measured by me; only the
  4-entry form was (M5). The 4-vs-8 count claim is taken from §2.3 and corroborated by R1/R2/R3 but is
  `NOT_OBSERVED` in this lane.
- The 1028-test suite and the `55 passed` v3 slice — not re-run (out of scope for a security lane and
  not needed for any finding here).
- The historical (baseline-producing) `host-discovery.json` bytes, invocation and run-state roots —
  not retained anywhere observable.
- The original command that produced `c6e5d058…`; the baseline plist bytes (only the digest is
  recorded — though I did reproduce that digest 3/3 from the still-present bundle).
- Whether `codesign --verify` / `swift build` reach the network internally (R7; monitoring is
  prohibited in this lane).
- Independent host/operator reproduction of the §5.4 re-render proof (R3).
- Whether the signed bundle can be given a durable tracked home (OD-9 / R10) and whether V1 is
  authorizable at the target-safety-validator layer (OD-8) — owner decisions, not measurements.

## 9. Verdict

**`NOT_CERTIFIED`**

The design's **security mechanism** survives my hostile attack: network/unknown/extra-exception key
widening is structurally prevented by the renderer's hardcoded 3-key literal on the governed build
path; the signed bytes are bound to the frozen render by a scratch-copy + pre-build-anchor procedure
that genuinely closes the R2-B1/R3-B1 overwrite defect; byte identity is **not** downgraded anywhere
(the A2/A3 parsed-equality relation is correct and the authority byte-oracle is carried byte-exactly
by B1); generation A is not laundered; the baseline is not silently replaced; R1–R11 are honestly
scoped; V1's missing host surface is disclosed rather than assumed; and §5.6 correctly specifies
allowlist **closure**. Under OD-1(a) as normatively written in §5.7b/§8 I could **not** construct an
end-to-end false "reproducible and non-widened" claim.

It nonetheless fails final security certification on two material internal contradictions, one of
which leaves a documented path for the only baseline-relative anti-widening predicate to be dropped:

1. **BLOCKER 1** — the recommended grant instrument **OD-3/M1** authorizes "superseding Step D
   clause 1 for generation B" while §5.7b requires that clause (as B1) to be **kept**, and §7 Tier 2
   makes a re-anchoring amendment mandatory in both branches. The predicate at stake is the sole
   baseline-relative anti-widening anchor, and no check detects the combination. This is R3-B2 only
   partially remediated.
2. **BLOCKER 2** — the newly added load-bearing **A16** record contradicts §5.5's "only … a field
   explicitly named for non-satisfaction" rule, so the design has no admissible content specification
   for the artifact that must carry the B1 / supersession record. This is a new hole introduced by
   the final remediation.

Both are resolvable inside the design's own frame without relaxing any security predicate: make OD-3
explicitly conditional (B1 retained under OD-1(a); supersession only as an owner-declared weakening
under OD-1(b)), delete or re-scope M1's "superseding clause 1" wording and §7's unconditional Tier-2
re-anchoring, and amend §5.5 to permit the baseline digest in the load-bearing A16 as a **satisfaction
target** while keeping the non-satisfaction-field rule for every other occurrence.

---

**Independence:** no sibling lane of this run was read. Every load-bearing claim above cites a file
line, a git SHA/blob, or a command with observed output. No majority vote was taken. No remediation,
implementation, live probe, network attempt, entitlement change, signing, or destructive git
operation was performed; all scratch output went to `mktemp -d` outside the repository.
