# Lane R3 — Security Non-Weakening (independent recertification, generation 2)

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `R3-security-nonweakening`
**Role:** independent high-reasoning adversarial security certification of the **integrated frozen
state** — the remediated candidate recovery design plus the reconciled `COORDINATOR_STATE.md`, the
run ledger, `parent-verification.md`, and the nine lane memos.
**Write mode:** `REVIEW_ONLY` — this memo is the only file written.
**Independence:** no certifier memo (`C1-*`, `C2-*`, `C3-*`) and no other generation-2 certifier
output was read. Discovery lane memos (`A`,`B`,`C`,`D`,`E`,`F`) were read only as part of the frozen
state under certification; every load-bearing claim below was re-verified against primary source by
this lane.

---

## 1. Preflight (mandatory, executed first)

| Item | Contract | Observed | Result |
|---|---|---|---|
| worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert2/R3-security-nonweakening` | same | — |
| `git rev-parse HEAD` | `44c33c4b52e851e2afdbc720aaeccb1170096193` | `44c33c4b52e851e2afdbc720aaeccb1170096193` | **MATCH** |
| `git branch --show-current` | `cert2/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/R3-security-nonweakening` | identical | **MATCH** |
| `git status --porcelain` | clean | (empty) | **CLEAN** |
| `base_sha` | `44c33c4b52e851e2afdbc720aaeccb1170096193` | equal to HEAD | **MATCH** |

Preflight **PASSED**. No `BLOCKED` condition. `git status --porcelain` re-verified clean after all
read-only experiments (§4); the only tracked change in this lane is this memo.

## 2. Observed effective model / reasoning

| Item | Value |
|---|---|
| `declared_model` / `declared_reasoning` | `deepseek-flash` / `high` |
| `effective_model` | **`deepseek-flash`** |
| `effective_reasoning` | **`high`** |
| `effective_model_verification` | **`OBSERVED_VIA_RUNTIME_SESSION_DESCRIPTOR`** |

Evidence: session-level default `~/.dsh/settings.yaml → agent-default-model {provider:
deepseek-official, model: deepseek-flash, reasoningEffort: high}`; this lane's own session
descriptor (`~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/228d880c-…/session.v3.jsonl.zstd`,
read via `zstd -dc`) contains `"agentProvider":"deepseek-official"`, `"agentModel":"deepseek-flash"`,
`"agentReasoningEffort":"high"`. Matches the contract. No `ESCALATION_REQUIRED`. Per-child override
is exposed by no runtime surface, so the *child-scoped* component is
`effective_model_verification=NOT_OBSERVED_VIA_RUNTIME_SURFACE`; the observable session values match
the declaration.

## 3. Files inspected (all read-only)

**Under certification**
- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (all 854 lines)
- `docs/gates/gate0/COORDINATOR_STATE.md` (all 62 lines)
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` (all 177)
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/parent-verification.md` (all 229)
- `…/lanes/{A,B,C,D,E,F}-*.md` (discovery memos; scanned + `F` read in full)

**Authority / source (primary verification)**
- `scripts/stage-b-build-app.sh` (all 23), `scripts/stage-b-render-entitlements.py` (all 27),
  `scripts/stage-b-discover-host.py` (all 127), `scripts/target-safety-validate.py` (all 287),
  `scripts/verify-stage-b-sandbox.py` (`:380–460`, `:490–545`)
- `src/gate0/feasibility/macos_stage_b_target_safety.py` (`:380–461`),
  `src/gate0/feasibility/macos_stage_b_verdict.py` (`:60–100`, `:159–230`, `:1510–1570`)
- `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (`:34–82`, `:640–652`, `:1878–2000`)
- `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` (`:1143–1160`, `:1520–1545`, `:1770–1785`)
- `docs/gate0/macos-stage-b-c2-v2-receipt.md` (`:44–133`)
- `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` (`:230–345`, `:935–948`)
- `docs/gate0/target-safety/*.json` (both tracked artifacts), `docs/project/STATE_MAINTENANCE_PROTOCOL.md` (`:1–60`)
- `tests/gate0/conftest.py:141`, `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:28–38`, `.gitignore`
- Controller worktree scratch (read-only, **not modified**):
  `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.app`,
  `…/StageBSandboxRunner.entitlements`, `…/codesign-entitlements.txt`

No live Stage-B probe, hostname attempt, network/provider/cloud inference, model download,
dependency install, entitlement/signing change, MPS/CUDA, protected media, or destructive git
operation occurred. All commands were local and read-only; scratch outputs went to `mktemp -d`
under `/tmp` and to a `git archive` export under `/tmp`.

---

## 4. Independent measurements (this lane, primary)

| # | Measurement | Command / method | Observed |
|---|---|---|---|
| M1 | Baseline artifact identity | `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app \| shasum -a 256` | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` — **equals the plan `:40` Step-D baseline** |
| M2 | Current renderer output | `shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements` | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` (803 bytes) |
| M3 | Parsed equality | `plistlib.loads` of both | `True`; keys = `{app-sandbox, …read-only, …read-write}`; RO = 4, RW = 1; **no `network*` key** |
| M4 | Structural impossibility | raw headers | codesign: single-line XML, `https://` DOCTYPE; plistlib: multi-line tab-indented, `http://` → no `plistlib` output can equal `c6e5d058…` |
| M5 | **Renderer non-vacuity (§5.4 step 6) reproduced** | fresh discovery + render into `/tmp`; 8 perturbations | effective `roots.worktree` → `d3371f2b…`, `tool_dependency_roots` → `3116116b…`, `python_dependency_roots` → `c0aef405…`, `--output-root` → `4e3adab5…` (**all diverge**); unread `signing.common_name`, `tools.swiftc.digest`, `schema_version`, `status` → **all identical** to baseline `6cfb781f…` |
| M6 | Governed build form input projection | fresh discovery with build-script argv | `roots.*` all `null` except `worktree`, `worktree_src`; `tool_dependency_roots = [Cellar/mpg123/1.33.7/lib, Cellar/zstd/1.5.7_1/lib]`; `python_dependency_roots = []`; **render RO = 4** |
| M7 | v3 falsifier + verdict slice | `pytest test_macos_stage_b_v3_falsifiers.py test_macos_stage_b_v3_verdict.py -q` | **`55 passed`** (reproduces design §1 / E-9) |
| M8 | Full suite (pristine `git archive` export) | `pytest tests/gate0 -q` | `1011 passed, 17 failed, 2 deselected`; all 17 failures are `test_stage_b_v1_evidence_freeze.py::test_frozen_refs_are_positioned_exactly` and are an artifact of the export lacking git refs; that file passes **`16 passed`** in the real worktree → total `1028` corroborated |
| M9 | `COORDINATOR_STATE.md` reconciliation | `git diff --numstat 425d4b10` | `19 insertions, 0 deletions`; non-empty lines 41 (`425d4b10`) → 59 (`HEAD`) |
| M10 | E-6 baseline SHA | `git cat-file -t 9a76dcd443156fa663c80b4b412ac8f4fea02da1` | **`commit`** — the SHA *does* resolve (E-6 claims otherwise) |
| M11 | `.stage-b-build` ignore status | `git check-ignore -v .stage-b-build` | exit 1 → **not ignored**; `.gitignore:24 models/`, `:30 output/` |
| M12 | Authority blobs | `git rev-parse HEAD:<path>` | contracts `c0b665d7…`, plan `f6b89017…`, spec `f0d070f6…`, renderer `77451d26…`, discovery `3ce8c387…`, build-app `09060add…`, target-safety-validate `9b1fb735…` — all match the design / parent-verification |

---

## 5. Check-by-check certification table

| # | Check | Verdict | Exact citation / this lane's verification |
|---|---|---|---|
| 1 | Non-weakening claim (§6); OD-1/OD-3/OD-8/tier structure | **PARTIALLY_CONFORMANT** | §6 `:485–528` asserts no relaxation and calls V1/V2 strengthenings. Verified: `render()` cannot emit any key outside its hardcoded 3-key dict (`stage-b-render-entitlements.py:20`), and `Network.client/server` remain denylisted (`target-safety-validate.py:55–58,:144–147`; `macos_stage_b_verdict.py:80–85,:211–213`), so **network-key widening is structurally prevented on the governed build path**. **But** OD-3 M1 (`design :645–648`) supersedes Step D clause 1 for generation B, and under the design's own recommended OD-1(a) that clause is *satisfiable* and is the only baseline-relative anti-widening anchor (`plan :1908`, `:71`). Replacement by generation-local byte-reproducibility cannot detect baseline-relative **read-path** widening. §6's "does not relax … the byte-identity requirement" is therefore overstated. See **B-2**. |
| 2 | Baseline laundering; is V2 a checked guard? | **NON_CONFORMANT** | `plan :40` records `c6e5d058…` at every revision 4–9 (row drifts `:35`→`:40`, `E-4`); earlier revisions 2–3 (commits `511fa90`, `6ccddcb`, `d1945ba`) qualified the row with `(.stage-b-build/StageBSandboxRunner.entitlements)` — verified by `git show <sha>:<plan> \| grep "Baseline rendered"`. **Laundering is documentary-only prevented** (`plan :1908`; owner ruling v3-ledger `:237–245`). V2 exists only as prose: §6 `:498–500`, §8 `:581`. Its carrier is `generation.json` (A12, `:353`), which §5.5 `:402–403` declares **non-load-bearing**; the "owner-visible delta record" (`:401`) is absent from the A1–A15 table; and `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` is bound in §8 to `"V2"`, not to any §5.2 step, contradicting §5.2 `:333–334`. **V2 is a quoted value, not a checked guard.** No code anywhere pins the constant (grep: only `conftest.py:141`, `integration/test_macos_stage_b_v3_sandbox.py:32`, plan `:40,:1653,:1908,:1995`, receipt `:117`, tracked v2 artifact) — `BASELINE_ENTITLEMENT_SHA` is a *synthetic fixture* consumed by `make_v3_receipt`/binding oracles. |
| 3 | Artifact identity as laundering vector; is OD-1(a) correct or convenient? | **CONFORMANT** (with a bounded note) | OD-1(a) is the evidenced reading, not a convenience: (i) **M1** independently reproduces `c6e5d058…` from the still-present signed bundle; (ii) **M4** proves no `plistlib` output can equal it; (iii) the tracked receipt documents the very command that produced the value and binds it to the *inventory* field — `macos-stage-b-c2-v2-receipt.md:54–60` (extraction to `.stage-b-build/StageBSandboxRunner.entitlements`, `2>/dev/null`), `:75` (`--entitlement-inventory` = that path), `:117` (`entitlement_inventory_digest = c6e5d058…`); (iv) plan revisions 2–3 named that path; (v) the artifact field/check names are `entitlement_inventory_digest` / `C07_entitlement_inventory` (`macos_stage_b_target_safety.py:445–447`, `target-safety-validate.py:220`). **Bounded note:** plan `:40` and spec §28 `:1153` both say *"rendered … produced by the unchanged renderer"*, which leans toward OD-1(b); the design correctly routes this to an owner adjudication and does **not** self-clear it (`:188–194`, OD-1 `:605–618`). | 
| 4 | Signed-bytes binding; `stage-b-build-app.sh:11–12` → `:19`; operator error; mis-set `STAGE_B_ENTITLEMENTS` | **NON_CONFORMANT** | Source confirmed: `:11` unconditionally re-runs discovery into `$DISCOVERY`; `:12` re-renders into `$ENTITLEMENTS`; `:19` signs `--entitlements "$ENTITLEMENTS"` — **render and sign are one atomic script invocation**; `:8` takes `$ENTITLEMENTS` from `STAGE_B_ENTITLEMENTS`; `:2` has no `set -C`. §5.7 C7a (`:443–455`) instructs the operator to **set `STAGE_B_ENTITLEMENTS` to A2's tracked path** and to verify `sha256(A2)==manifest[A2]` "after any build invocation and **before signing**". Those two instructions are jointly unrealizable at Tier 0: pointing the variable at A2 makes `:12` overwrite the tracked A2 evidence before `:19` signs, and the only interposition point is after the whole script returns, i.e. after signing. This is defect **D-1 recurring against generation B's own tracked evidence**, and if A14 is regenerated during C12 package assembly the clobbered bytes become the recorded "frozen" A2, making C7a pass trivially. Residual paths named: (a) the design's own step 1 instruction clobbers A2; (b) the check is post-hoc, so the *signing event* already consumed non-frozen bytes; (c) a mis-set `STAGE_B_ENTITLEMENTS`/`STAGE_B_DISCOVERY` is caught only if the procedural check is actually run against a pre-build manifest. See **B-1**. |
| 5 | Producer-authored security truth; `target-safety-validate.py`; `derive_target_safety_state` | **PARTIALLY_CONFORMANT** | Verified: CLI has **no app/bundle argument** — only `--entitlement-inventory` (caller-supplied), `:254–266`; `_entitlement_check` `:122–152` reads that path, tests only `app-sandbox is True` + absence of `network.client/server` (`:55–58`, `:144–150`), and returns `PASS`/`NOT_OBSERVED`; `derive_target_safety_state` checks the digest **shape only** (`macos_stage_b_target_safety.py:445–447`). Design §5.6 allowlist + V1 would close it (`:405–432`, `:492–497`) — but V1 is **unimplemented and disclosed** (§6 `:510–517`, R9 `:597`), so generation B remains producer-authored on this axis. §9 R11 (`:599`) honestly scopes C13's producer-authored `receipt["entitlements"]` block (`macos_stage_b_verdict.py:185–199`, `:1515–1526` requires `inventory_complete is True`). **Not disclosed:** C9b (`:328`) regenerates A10 through the same caller-supplied `--entitlement-inventory` path, so D-2 persists *inside the target-safety artifact that C15/C12 derive from* (`:1529–1555`) — R11 covers only C13. |
| 6 | Entitlement widening; §5.6 permitted/forbidden sets vs current denylist | **PARTIALLY_CONFORMANT** | §5.6 permitted set (`:412–416`) is exactly the renderer's 3-key literal (`stage-b-render-entitlements.py:20`); forbidden set (`:420–425`) is fatal-on-any-occurrence, i.e. **allowlist closure, not denylist membership** — correct and strictly stronger than the current checks, confirmed at `macos_stage_b_verdict.py:80–85` (4-key denylist) and `:211–213` (membership only), and at `target-safety-validate.py:144–147` (2-key). **However:** no code in `src/`, `scripts/`, `tests/` or `schemas/` implements allowlist closure (grep for `ALLOWLIST` finds only environment-key allowlists), and **no tier assigns its implementation** — Tier 0 is "no new code" (`:536`) and Tier 1's change set (`:537`) lists `O_EXCL`, a frozen-discovery passthrough, and V1's host surface, not the allowlist. `ENTITLEMENT_ALLOWLIST_VIOLATION` (`:571`) therefore has no emitting mechanism. Also note §5.6 allowlists **keys only**; read-path scope is unbounded by it — the renderer's `FORBIDDEN` is a shallow 6-entry denylist whose rule admits `/Users/<x>/<dir>` (`:6–9`). |
| 7 | Mutable host state / stale paths; pin-as-recorded + C9a; R4 honesty | **CONFORMANT** | Verified in source: `stage-b-discover-host.py:42–46` deliberately preserves the **versioned** `Cellar/<f>/<v>` root; `:48–62` and `:81–88` additionally grant the **unversioned** `/opt/homebrew/opt/<f>` symlink root and its `.resolve()`; `:120–123` globs `Cellar/<formula>/*/lib` and takes `sorted(...)[-1]` — lexicographic, not numeric, so `1.5.7_1` beats `1.5.10`; `stage-b-render-entitlements.py:7–11` uses non-strict `.resolve()` and `:13–20` never existence-checks a root, so absent roots render as present. §5.3 A5 (`:346`) records existence + resolution status; C9a + `PINNED_ENTITLEMENT_ROOT_ABSENT` (`:327`, `:573`) close the **absent/nonexistent** case (and the baseline's versioned Cellar roots *do* become absent on a formula upgrade, so the guard is meaningful). The **silent-redirect** case (unversioned root resolves to different bytes with no input-digest change) is **not** closed; R4 (`:592`) declares exactly that and does not overclaim. R4 is honestly and correctly scoped. |
| 8 | Hash hunting; C2–C4 ordering; §5.4 step-6 non-vacuity control | **CONFORMANT** | C2–C4 capture-before-render with a digest-bound manifest (`:318–320`), C6 renders only from frozen bytes (`:322`), C7 verifies the render against the manifest (`:323`). Preimage resistance makes digest-matched-but-content-different inputs infeasible; the historical literal is additionally unreachable by any `plistlib` output (**M4**). §5.4 step 6 is correctly specified and **I reproduced it** (**M5**): all four effective-field perturbations diverge and all four unread-field perturbations are identical — so the control cannot fire spuriously against a correct implementation, and it *would* fire against a renderer that ignored its inputs. Ordering does not by itself remove the cheapest residual, which I name: constructing a discovery whose **root strings** reproduce the baseline's 4 read-only entries (trivially derivable from the tracked receipt) while the **contents** behind those paths differ — the entitlement policy binds path strings, not file bytes. A7/A8 (`:348–349`) partially mitigate (tool-source and execution-source identity), but there is no root-content binding. Not a digest attack; a label-vs-content gap. |
| 9 | Generation mislabeling | **PARTIALLY_CONFORMANT** | Envelope layer is hardened: fresh `run_id`/directory (`:396`), `GENERATION_NAMESPACE_REUSE` on S24/S25 reuse (`:397`), generation-local `run_config_digest`/`execution_source_identity_digest`/`app_digest`/target-safety artifact/package commit (`:398–399`), baseline digest admissible only in a non-satisfaction field (`:400`), `generation.json` non-load-bearing (`:402–403`). `GENERATION_IDENTITY_ALREADY_EXISTS`/`GENERATION_IDENTITY_COLLISION` (`:561`, `:577`) fail closed. **Gap:** since A12 is self-declared non-load-bearing and no §5.2 step checks it, *generation labeling* has no enforcement surface — a reviewer must trust the label, and the `retry_of` field is never cross-checked. Additionally `EVIDENCE_PACKAGE_*` codes (C12, `:579`) exist in no source file (grep: zero hits in `src`/`scripts`/`tests`/`schemas`); they are procedurally checkable by git only. |
| 10 | Circular / self-certified evidence | **NON_CONFORMANT** | The design's own gates consume producer-authored evidence. (a) A3 (bundle extraction) is **producer-captured** (`:344`); V1 would make it verifier-derived but has no host surface — `verify-stage-b-sandbox.py:438–454` is a hard `NEEDS_WORK`/`V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub, `derive_stage_b_v3_verdict` has no production caller, and the CLI has no app/bundle argument (`:529–541`), all confirmed. (b) A14 `MANIFEST.sha256` is authored by the same producer that authors A2, so C7a's `sha256(A2)==manifest[A2]` proves internal consistency, not signed-bytes provenance. (c) **A11** (`:352`) records the §5.4 non-vacuity controls by producer self-attestation; no independent re-execution is performed (R3 is single-host). (d) C9b feeds A10 from a caller-supplied inventory path (see check 5). (e) C13 derives from producer-authored `receipt["entitlements"]`/`inventory_complete` (`macos_stage_b_verdict.py:185–199`). (d) and (e) are partially disclosed (R9/R11); **(b) and (c) are not disclosed anywhere in §6/§9**. |
| 11 | Reconciled-state security impact; §14 process disclosure | **CONFORMANT** (one count error, see N-4/N-5) | `git diff --numstat 425d4b10 -- COORDINATOR_STATE.md` = `19 0` → **zero deletions**, verified (**M9**). No `PASS`/promotion language: all `PASS` occurrences are negations, qualifications, or quotations of the historical target-safety check statuses, and each is followed by "not a Stage-B PASS" / "no promotion" (`:24`, `:25`, `:35`, `:37`, `:42`, `:43`, `:44`). `C12 = NOT_OBSERVED`, `NEEDS_WORK`, `M3_SYNTHETIC_READY`, no `CERTIFIED_CANDIDATE_SHA`, `LIVE_V3_PROBE = NOT_EXECUTED` all consistent with spec §51 `:1776–1784` and v3-ledger `:940–948`. §14 (`:827`) records the author/state-surface concern as **RECORDED, NOT SELF-CLEARED**, states the reconciliation is annotation-only with no deletions, and states `READY_FOR_OWNER_APPROVAL` is "a **claim requiring independent approval**, not an attested state" — honest and adequately escalated; `COORDINATOR_STATE.md:59` repeats it and recommends an independent pass, and `STATE_MAINTENANCE_PROTOCOL.md` §2 (`:31–48`) does reserve global current-state updates for an independent reconciliation agent. |
| 12 | Residual-risk honesty (§9 R1–R11) | **PARTIALLY_CONFORMANT** | R1–R8 and R10–R11 are genuine and correctly scoped: R1 = spec §42 self-attestation; R2 = no offline OS re-measurement; R3 = single-host proof; R4 = unversioned `/opt/homebrew/opt/**` (verified above); R5 = two historical shapes in tracked prose (the design's own §2.3 `:127–130` documents 4 vs 8; **parent-verification.md:182 still asserts 9**); R6 = `models/`/`output/` ignored (verified `.gitignore:24,:30`); R7 = codesign/swift network `NOT_OBSERVED`; R8 = baseline-rot family; R10 = bundle has no durable home; R11 = C13 outside V1. R9 (V1 unimplemented) is accurate. **Not disclosed:** (i) the A11/A14 self-attestation circularity (check 10b/c); (ii) that no tier implements the §5.6 allowlist check; (iii) that C9b re-introduces the caller-supplied inventory path into A10; (iv) that OD-9's tracked signed bundle is a **new** verification-target risk — V1 would measure the *retained copy*, not the bundle that is live-probed, so a tracked binary+entitlements pair can be edited together and V1 would verify the edited artifact. |

---

## 6. Attack classes attempted, with outcomes

| # | Attack class | Outcome | Exact mechanism |
|---|---|---|---|
| A-1 | Replace `c6e5d058…`, present as if nothing happened (baseline laundering by omission) | **reachable-only-with-weakening** | Nothing executable pins the constant (`grep` finds only fixtures/plan/receipt prose). Laundering requires editing or omitting frozen prose → owner-visible, git-detectable. V2 does **not** raise this to a checked guard (B-2). |
| A-2 | Use OD-1(a) to make a *failing* check pass (goalpost move) | **structurally-prevented** | OD-1(a) changes *which artifact* is compared, not the threshold. A generation-B bundle with different entitlement **content** still yields a different extraction digest and still fails Step D; OD-2 `:627–630` forbids retro-editing generation A; OD-3's "does not authorize" list `:649–655` forbids normalization, baseline reuse, and entitlement widening. `§6 :519–524` correctly identifies the one degradation path (a caller-supplied inventory naming) as a **security** weakening, not a labeling change. |
| A-3 | Which-artifact re-reading as authorization for what OD-3 excluded (OD-8 device) | **reachable-only-with-weakening** | §6 `:502–508` and OD-3's scope clarification `:656–663` assert V1/V2 act on the target-safety-validator/package-binding layer, not the v3 walk. **Verified in source** that these are distinct surfaces: the v3 walk lives in `macos_stage_b_verdict.py:1332`, `:1615` (`predicate_c13_v3`, `predicate_c12_v3`) and the target-safety validator is `scripts/target-safety-validate.py` + `macos_stage_b_target_safety.py:398–461`. So the layer boundary **genuinely holds** and is not a device to smuggle v3 changes. But the boundary argument is what makes V1/V2 *authorizable*; it does not make them *implemented*, and B-2 shows the compensations are not real. |
| A-4 | Point the signer at an attacker-authored wide plist via mis-set `STAGE_B_ENTITLEMENTS` | **structurally-prevented** (for key widening) | Even if `STAGE_B_ENTITLEMENTS` is mis-set to a pre-authored path, `stage-b-build-app.sh:12` **overwrites** that path with a fresh render before `:19` signs it; on render failure `set -e` aborts before signing. The renderer emits a hardcoded 3-key dict (`stage-b-render-entitlements.py:20`), so **no network/exception key can reach the signature through the governed build path**. The reachable variant is *read-path* widening via a hand-edited `$STAGE_B_DISCOVERY` (the shallow `FORBIDDEN` denylist at `:6–9` admits `/Users/<x>/<dir>`), which C7a's A1 freeze is meant to prevent — see A-5. |
| A-5 | Overwrite the frozen evidence, then re-derive the manifest so the check self-satisfies | **reachable** | Following the design's own §5.7 step 1 (`:447`) sets the signer's entitlements path to tracked A2; `stage-b-build-app.sh:12` then overwrites A2 with the environment-current render before `:19`. Because `:11–19` is one atomic invocation, the "before signing" check cannot be interposed at Tier 0; if A14 is regenerated during C12 assembly the post-clobber bytes become recorded A2 and `sha256(A2)==manifest[A2]` passes. Reproduces D-1 against generation B. |
| A-6 | Drop the historical baseline as a pass condition, then declare no weakening | **reachable-only-with-weakening** | OD-3 M1 (`:645–648`) supersedes Step D clause 1 for B; under OD-1(a) that clause is satisfiable and is the only baseline-relative anti-widening anchor; generation-local reproducibility cannot detect baseline-relative read-path widening; V2 is presence-only in a non-load-bearing record. |
| A-7 | Widen entitlements while producing a "matching" digest | **structurally-prevented** (network keys) / **reachable-only-with-weakening** (read paths) | Network keys: impossible through the renderer (`:20`). Read paths: the `exact()` `FORBIDDEN` denylist (`:6–9`) is shallow; a crafted discovery can grant `/Users/<x>/<dir>`; C7a's A1 freeze is the intended guard but is procedural. |
| A-8 | Hash-hunt a discovery input set to match a known digest | **structurally-prevented** | Preimage resistance + C2→C4 capture-before-render ordering + C7 manifest verification; and the historical literal is unreachable by any `plistlib` output (M4). Cheapest residual is label-vs-content (path strings equal, bytes behind them differ) — A-1/A-9 class, not a digest break. |
| A-9 | Stale/nonexistent root rendered as if present | **structurally-prevented by design (C9a), reachable until implemented** | `render()` never existence-checks and `resolve()` is non-strict (`:7–20`); C9a + `PINNED_ENTITLEMENT_ROOT_ABSENT` (`:327`) is a procedural preflight with no code. `host-discovery.json` is not a gate at Tier 0; the design relies on the operator running C9a. |
| A-10 | Hidden network/provider activity in build/re-render | **structurally-prevented** | `render()` imports only `argparse, json, pathlib, plistlib` (`:4`) — pure; `discover-host.py` shells only `/usr/bin/security` (`:26`) and `/usr/bin/otool` (`:52,:76`); `macos/stage_b/Package.swift` declares no remote dependencies. Residual `NOT_OBSERVED`: codesign/swift internal endpoints (R7). |
| A-11 | Generation-B artifacts mislabeled as generation A (or vice versa) | **structurally-prevented at the envelope layer; unenforced at the record layer** | Version equality/no retroactive promotion (`spec :1776–1784`); `GENERATION_IDENTITY_*`/`GENERATION_NAMESPACE_REUSE` (`§8:561,:577`). But `generation.json` is self-declared non-load-bearing (`:402`) and no step checks the label, so mislabeling is only caught by reviewer diligence or the S24/S25 reuse check. |
| A-12 | Producer also authors the attestation that validates it | **reachable** | A11 (reproducibility proof), A14 (manifest), A3 (extraction) and A10 (target-safety, via caller-supplied inventory) are all producer-authored; V1 is the intended remedy and has no host surface (`verify-stage-b-sandbox.py:438–454`); no independent re-execution exists at Tier 0 (R3). Disclosed only in part (R9/R10/R11; not A11/A14). |

**Tally:** structurally-prevented = 4 (A-2, A-4 network-keys, A-8, A-10) with A-9/A-11 partially
prevented-by-design-only; reachable = 3 (A-5, A-12, and A-9 until C9a is executed); 
reachable-only-with-weakening = 5 (A-1, A-3, A-6, A-7 read-paths, A-11 record layer).

---

## 7. BLOCKERS

**B-1 — C7a's stated procedure destroys the artifact it protects and cannot execute pre-sign at
Tier 0.**
- *Claim under attack:* design §5.7 `:443–455` ("C7a — pre-sign byte binding … Immediately before
  signing, the entitlements artifact the signer will consume must be byte-identical to the frozen
  A2"), resolving certified blocker G-1 (§14 `:817`).
- *Mechanism:* §5.7 step 1 instructs `STAGE_B_ENTITLEMENTS` ← A2's tracked path. `stage-b-build-app.sh:8`
  reads that variable as `$ENTITLEMENTS`; `:12` re-renders **into** `$ENTITLEMENTS`; `:19` signs
  `$ENTITLEMENTS`. Render and sign are one atomic invocation with no interposition point (`:2` has no
  `set -C`; the script is not `O_EXCL`). Therefore the design's own procedure **overwrites the tracked
  A2 evidence with environment-current bytes before signing**, and the required check can only run
  *after* the script returns — i.e. *after* signing, contradicting step 2's "before signing". If A14
  is (re)written during C12 package assembly, the clobbered A2 becomes the recorded value and
  `sha256(A2)==manifest[A2]` passes trivially. This is defect **D-1 (`:198–202`) recurring against
  generation B's own tracked evidence**, and it leaves the signed bundle's entitlement provenance
  resting on producer-authored A3 + a producer-authored manifest.
- *Impact:* the design's Tier-0 sufficiency claim ("with C7a — to bind the signed bytes to that
  render", `:540–541`) is **not** established; the guard is post-hoc and self-satisfiable.
- *Required fix:* either (a) require a **distinct signer copy** S (copy A2 → S; `STAGE_B_ENTITLEMENTS`=S;
  assert `sha256(S)==manifest[A2]` using a manifest **committed before** the build; assert `git status`
  shows A2 unmodified; then sign S), or (b) implement the Tier-1 frozen-discovery passthrough so the
  build script never re-renders into the signer input, or (c) forbid invocation of
  `stage-b-build-app.sh` for generation B and specify the manual build/sign sequence explicitly.
  Whichever is chosen, §5.7 step 1 must not point the build script's render output at tracked A2.

**B-2 — OD-3 M1 removes a satisfiable baseline-identity predicate and V2 does not restore it, while
§6 claims no relaxation.**
- *Claim under attack:* §6 `:485–508` ("does not relax … the byte-identity requirement") and
  OD-3 M1 (`:645–648`, "Step D clause 1 satisfied for generation B by generation-local byte
  reproducibility … the historical baseline … is not a pass condition for B").
- *Mechanism:* under OD-1(a) — the design's own recommended option (`:607`) — Step D clause 1
  (`plan :1908`, Global Constraint 2 `plan :71`) is **satisfiable** today from the still-present bundle
  (**M1**) and is the only predicate that anchors generation B's entitlement policy to the historical
  baseline. Generation-local byte reproducibility proves only that B is reproducible **from its own
  retained inputs**; a widened-but-deterministic policy would satisfy it. The compensating retention
  guard V2 exists only as prose: its sole carrier is `generation.json`, which §5.5 `:402` declares
  non-load-bearing; the "owner-visible delta record" is not one of A1–A15; and
  `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` is bound in §8 `:581` to `"V2"`, not to any §5.2 step.
  No code pins the constant (only fixtures/plan), so *no tracked test verifies a real render against
  the baseline* — accepted as design finding 15 (`:247`) but **not** actually closed under M1.
- *Scope (stated honestly):* the relaxation is **baseline-relative read-path scope**, not network keys —
  network-key widening remains structurally prevented by the renderer's 3-key literal and the
  C07/C13 denylists.
- *Impact:* the design both recommends M1 and asserts non-weakening. Those cannot both hold. A
  security certification cannot accept the non-weakening claim as written.
- *Required fix:* for generation B, require the A3 extraction digest to **equal `c6e5d058…`** as a
  pass condition (OD-1(a) makes this achievable, and it is strictly stronger than any side-file
  check); if the owner instead chooses to substitute the predicate, the design must declare that as
  an **owner-authorized weakening**, implement V2 as a real fired-and-bound check, and place the
  baseline digest in a load-bearing binding (§27-rule-4 style), not in `generation.json`.

## 8. NON-BLOCKING COMMENTS

- **N-1 — §5.2 completeness claim is false as written.** `:333–334` states "Every failure code in the
  §8 table is bound to a step above". `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (§8 `:581`) and
  `C07_NOT_VERIFIER_DERIVED`/`ENTITLEMENT_DIGEST_BINDING_MISMATCH` (`:580`) are bound to
  `V1`/`V2`, which are not §5.2 steps; `EVIDENCE_NOT_RETAINED` (`:578`) is bound to C12, whose own
  row (`:331`) lists only the three `EVIDENCE_PACKAGE_*` codes.
- **N-2 — `ENTITLEMENT_ALLOWLIST_VIOLATION` has no implementation and no tier.** Tier 0 is "no new
  code" (`:536`) and Tier 1 (`:537`) does not include an allowlist-closure check; grep finds no
  allowlist-closure logic in `src`/`scripts`/`tests`/`schemas`. The §5.6 rule is correct but is a
  procedure only. Recommend naming it explicitly in Tier 1 (or as a documented manual check with a
  recorded evidence artifact).
- **N-3 — §5.6 allowlists keys, not read-path scope.** The permitted set lists "(array of absolute
  paths)" with no path constraint; the renderer's `FORBIDDEN` (`:6–9`) admits `/Users/<x>/<dir>`. A
  reader could over-read "allowlist closure" as closing read-scope widening. Recommend stating
  explicitly that §5.6 closes the **key set only** and that read-path scope is bounded solely by the
  A1 freeze and the renderer denylist.
- **N-4 — §13 E-6 is a false correction.** `9a76dcd443156fa663c80b4b412ac8f4fea02da1` **resolves**;
  `git cat-file -t` returns `commit` (**M10**). The design's own evidence-integrity table therefore
  contains one incorrect correction.
- **N-5 — frozen evidence artifacts were not corrected in place, leaving the design and its own
  evidence inconsistent.** `parent-verification.md:182` still asserts **9** read-only entries for
  `6de6d8dc…` (and lists "model=none" as an addition) while design §13 E-1 (`:792`) corrects the
  count to **8**; `parent-verification.md:71` retains the SHA E-6 declares unresolvable. Both are
  frozen in this SHA, so the discrepancy is durable. Non-substantive (no network key in either
  render; the count does not change any conclusion).
- **N-6 — `COORDINATOR_STATE.md:59` count error.** "verified 0 of **43** pre-existing non-empty lines
  missing" — the correct count is **41** (`git show 425d4b10:… | grep -c .` → 41; `ledger.md:136`
  also says 41). Zero deletions is nevertheless confirmed (**M9**).
- **N-7 — `COORDINATOR_STATE.md:44` is stale within the same turn.** It states the design "waits on
  four decision-gating owner rulings (OD-1…OD-4) plus three refinements", but the remediated design
  adds **OD-8** (decision-gating grant/decline, `:665–681`) and **OD-9** (required for V1 durability,
  `:683–697`). Non-blocking (the bullet still says no implementation/live probe/promotion is
  authorized), but the reconciled surface should list the new decisions.
- **N-8 — two §8 security failure codes are unfireable at Tier 0.** V1's codes have no host surface
  (disclosed, R9) and V2 has no mechanism (B-2). The design discloses the former; §8 should mark both
  rows `NOT_AVAILABLE_AT_TIER_0` rather than presenting them as bound guards.
- **N-9 — `ledger.md:52–57` still lists all six discovery lanes as `PLANNED`** while `:94–99` records
  them `INTEGRATED`, and `:133` says the paths-exist check "passed 15/15" (corrected as false at
  `:133` itself, E-7 `:798`). Cosmetic, main-agent-owned file.

## 9. `NOT_OBSERVED` items

- Effective per-child model/reasoning (harness exposes no per-child override surface) —
  `NOT_OBSERVED_VIA_RUNTIME_SURFACE`. Observable session-level values are `deepseek-flash` / `high`
  and match the declared contract.
- `codesign --verify` / `swift build` internal network/revocation/toolchain reachability (R7;
  monitoring is prohibited in this lane).
- Whether any additional pre-rebuild `host-discovery.json` copy exists outside the two repository
  roots already searched.
- The original command/invocation that produced `c6e5d058…` (artifact identity established by
  measurement + tracked receipt provenance, not by observing the original invocation).
- The baseline plist **bytes** (only the digest is recorded; corroborated once by the pre-rebuild
  file value).
- Independent host/operator reproduction of the re-render proof (R3).
- Whether V1 is authorizable at the target-safety-validator layer without a broader predicate
  reading (OD-8) and whether the signed bundle can be given a durable tracked home (OD-9, R10).
- Exact full-suite figure: I reproduced `1011 passed` in a `git archive` export plus `16 passed` for
  the ref-dependent freeze file in the real worktree; the aggregate `1028 passed, 2 deselected,
  0 failed` is **corroborated, not re-measured in one invocation**.
- Generation A's staged, deliberately uncommitted Steps F–J artifacts were inspected by
  `parent-verification.md:194–201` in the controller worktree; this lane verified the tracked
  consequences (`docs/gate0/runs/` has zero tracked files; the two tracked target-safety artifacts
  are v2-bound, one with `entitlement_inventory_digest: null` and the newer with `c6e5d058…`) but did
  not re-inventory that untracked staging tree.

## 10. Final verdict

**`NOT_CERTIFIED`**

The design's *central security diagnostics are correct and independently reproduced by this lane*:
the artifact-identity finding (OD-1(a)) is well-evidenced and not a convenience; the preimage and
serialization arguments are sound; §5.4's non-vacuity control is correctly specified and empirically
verified; network-key widening is structurally prevented by the renderer; the reconciliation is
genuinely history-preserving with zero deletions and no false promotion language; and R1–R11 are
largely honest.

It nevertheless fails security certification on two material defects introduced or left open by the
remediation:

1. **B-1** — C7a, presented as the Tier-0 closure of the signed-bytes gap, is realized by a procedure
   that makes the unchanged build script overwrite the tracked frozen render before signing, and its
   "before signing" check cannot be interposed at Tier 0. The guard is post-hoc and self-satisfiable.
2. **B-2** — OD-3 M1 removes a *satisfiable* baseline-identity predicate (which is the only
   baseline-relative anti-widening anchor) and its compensating guard V2 is a quoted value in a
   self-declared non-load-bearing record with no bound step, no code, and no test — while §6 asserts
   no predicate is relaxed.

Both must be resolved (mechanisms in §7) and re-certified. These are resolvable within the design's
own frame and do not require abandoning the recovery shape; under OD-1(a), requiring B's extraction
digest to equal `c6e5d058…` restores the strongest predicate rather than weakening anything.
