# Final recertification closeout — Gate-0 Stage-B C² v3 reproducibility-recovery **remediation**

**Run:** `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification`

**Authorization (owner instruction, this turn):** ONE independent final recertification generation for
the remediated recovery design at `e241d4ee5018c93a2da1fb69274e842c5aed7ce0`. **Certification-only.**
Authorized: independent review, local evidence verification, certification memos, certification
ledger/closeout documentation. **Not** authorized: remediation, design edits, implementation,
implementation planning, live Stage-B execution, provider/network activity, model download, dependency
installation, entitlement/signing widening, Gate promotion, protected/archive media.

**No remediation was performed. No blocker was repaired. Where a blocker was found it was recorded.**

## PRIMARY_DISPOSITION

`GATE0_REPRODUCIBILITY_RECOVERY_REMEDIATION_FINAL_NOT_CERTIFIED`

## Subject and identity

| Field | Value |
|---|---|
| `CERTIFIED_FROZEN_SHA` (frozen certification base — object under review) | `e241d4ee5018c93a2da1fb69274e842c5aed7ce0` |
| `CURRENT_CONTROLLER_SHA` | the tip of `controller/gate0/portfolio-v1` — the commit that introduces **this** closeout file, identifiable by `git log -1 -- docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md`. It is deliberately **not** asserted here: a commit cannot record its own SHA, and asserting an unrecorded anchor is exactly the `MB-1` defect class this design family exists to eliminate. The end-sync section of the run ledger records it forward after the push. |
| `CURRENT_MAIN_SHA` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unchanged) |
| Design path | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` |
| `DESIGN_BLOB` | `1454b4649872905ef49d12191ddfaf6e96d0481d` |
| `DESIGN_SHA256` | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` |
| Design line count | 1593 (162597 bytes) |
| `DESIGN_MODIFIED` | **NO** — the design bytes are byte-identical at the frozen base and at the final head (`git rev-parse <base>:<design>` == `git rev-parse HEAD:<design>`) |
| `RUNTIME_CODE_MODIFIED` | **NO** — `git diff --name-only 9c3fea78 HEAD -- src/ scripts/ tests/ schemas/ macos/` is empty |
| `CANONICAL_MAIN_MODIFIED` | **NO** — local `main` == `origin/main` == `e551bec3…`; no commit of this turn touches `main` |
| `LIVE_PROBE_EXECUTED` | **NO** — no v3 run artifact exists at any commit; `docs/gate0/runs/` untracked; `scripts/stage-b-signed-controller.py:680` hardcodes `live_v3_probe_executed: False` |
| `NETWORK_PROVIDER_ACTIVITY` | **NO** — no provider/cloud inference or transport; no hostname attempt; all remote git activity was the two `git fetch --prune origin` sync reads plus one non-force push of the controller branch |
| `MODEL_DOWNLOAD` | **NO** |
| `DEPENDENCY_INSTALL` | **NO** |
| `PROTECTED_MEDIA_TOUCHED` | **NO** |

The frozen object under review remained **exactly** `e241d4ee…` for the whole wave. Every lane started
from that SHA. The design blob, sha256 and line count were re-verified by the parent and by every lane.

`FINAL_RECERTIFICATION_BLOCKED_BASE_MOVED` **did not fire**: `origin/controller/gate0/portfolio-v1`
equalled `e241d4ee…` and `origin/main` equalled `e551bec3…` at the start-of-turn fetch (exit 0).

## Lane verdicts

The owner instruction specified four lanes `RC1`…`RC4`. **Two lanes (`RC1`, `RC3`) committed their
memos to a wrong run namespace and were rejected on process grounds; both scopes were respawned as
fresh, path-corrected `high` lanes from the same frozen base.** The report below gives the accepted
lane that covers each assigned scope, and records the rejected predecessors in full.

| Assigned scope | Accepted lane | Reasoning | Base | Head | Memo commit | `RC*_VERDICT` |
|---|---|---|---|---|---|---|
| RC1 authority / provenance / owner-decision | `RC1R-authority-provenance-owner-decision` | high | `e241d4ee` | `99661816de0cbd3bcbe7d01599912c7056ce9cc9` | `9966181` (blob `b2dff935…`) | **`NOT_CERTIFIED`** |
| RC2 evidence lifecycle / reproducibility | `RC2-evidence-lifecycle-reproducibility` | high | `e241d4ee` | `500201735c62925a71bb38602d0448ea61c7a74b` | `5002017` (blob `36c63f81…`) | **`NOT_CERTIFIED`** |
| RC3 security / adversarial non-weakening | `RC3R-security-adversarial-nonweakening` | high | `e241d4ee` | `447822d3b728630ba6379ac1882c40e96a74a169` | `447822d` (blob `cd9eb8d2…`) | **`NOT_CERTIFIED`** |
| RC4 independent state / review completeness | `RC4-state-review-completeness` | high | `e241d4ee` | `f1d6b6d4589e02da8c69760aab74e13e3b973839` | `f1d6b6d` (blob `d6a97209…`) | **`STATE_AND_REMEDIATION_NOT_CERTIFIED`** |

`RC1_MEMO_COMMIT` = `9966181`. `RC2_MEMO_COMMIT` = `5002017`. `RC3_MEMO_COMMIT` = `447822d`.
`RC4_MEMO_COMMIT` = `f1d6b6d`. All four accepted memos are **byte-identical** to their lane commits
(verified by `git hash-object` vs `git rev-parse <lane-head>:<memo>`, 4/4), and each lane's
`git diff --name-only <base> HEAD` returns **exactly** its own memo path with an empty untracked listing.

**Rejected predecessors (process, not substance):**

| Lane | Head | Wrong namespace it wrote to | Memo blob / sha256 / lines |
|---|---|---|---|
| `RC1` | `79171eeb9b0f1ddda391d0119b1c291699340889` | `…-remediation-final-certification/lanes/RC1-…md` (missing the `re`) | `56f18841…` / `ef4aa855…` / 545 |
| `RC3` | `9d46d73baf7b1088e37f929882db3b71e14556e9` | `…-remediation-final-certification/lanes/RC3-…md` | `a6389c2d…` / `763cfc1c…` / 553 |

Both wrote outside their declared `allowed_write_paths`, which `SUBAGENT_LANE_PROTOCOL.md` §4.1 makes a
hard `REJECTED` condition. Their evidence is preserved in their lane commits; neither was integrated;
neither namespace exists in the canonical worktree or in any commit. Their reported verdicts were
`CERTIFIED` (RC1) and `NOT_CERTIFIED` (RC3); because they could not be accepted as integrated lane
memos, the scopes were respawned. **The respawned verdicts above are the accepted ones.**

## Material blockers (union of justified findings, parent-verified)

Do **not** majority-vote: each blocker below was independently re-derived by the parent from the design
text and, where applicable, from the repository, without relying on any lane report. Line numbers are
the design's lines at the frozen base.

### MC-1 — the pre-build anchor commit `S` is unsatisfiable: A14 and A17 form a mutual digest cycle

- **Raised independently by** `RC1R` (N-1) and `RC2` (RC2-BLK-1). **Parent-confirmed.**
- `:472` (A14) defines the frozen-input manifest as "the digest of every artifact that exists at the
  pre-build freeze (A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build), **A17**)" and
  states "its own digest is recorded in A17".
- `:475` (A17) records "the digests of **A1, A2, A7, A14, A15**".
- `:416` and `:691–695` (C7b) commit **A14 and A17 together** as the single pre-build anchor commit `S`,
  and `:694–695` fails `PREBUILD_ANCHOR_NOT_FROZEN` unless every anchor reads back from `S` equal.
- The parent's search for any acyclicity, mutual-reference or exclusion text
  (`grep -nE "exclud|acyclic|circular|mutual|other than A17|except A17|A17 is not|not in A14|A14 is not"`)
  found **none**.
- **Consequence:** A14's bytes depend on A17's final bytes and A17's bytes depend on A14's final bytes,
  with no fixed point. `S` cannot be created; C7b's own guard makes C9 unreachable. The entire
  mechanism `MB-5` was supposed to deliver is **unimplementable as written**.
- **Class:** the `MB-1`/`RD-7` unsatisfiability class, recurring on the artifact pair that carries
  `MB-5`'s mechanism. **⇒ `MB-5` NOT CLOSED.**

### MC-2 — the frozen manifest is re-verified at C10 after A16 has been rewritten at C7c

- **Raised by** `RC2` (RC2-BLK-2). **Parent-confirmed.**
- A14 (`:472`) lists **A16(pre-build)** and **A12(open)** and is described as "verifiable with
  `shasum -c`".
- A16's creating stages are C7b (pre-build portion) and **C7c** (result/delta) (`:498`), the fail-closed
  rule requires A16 to carry `b1_result` (`:748`), and `BASELINE_ANCHOR_NOT_APPLIED` is bound to
  "**C7c** (post-sign; record A16)" (`:1001`).
- Execution order is `… C9b → C7c → C10 …` (`:426–428`), and §5.4 step 1 — part of C10 — requires
  "Verify `MANIFEST.sha256`" (`:512`).
- **Consequence:** on a correct run A16's bytes differ from their A14 entry before C10, so the manifest
  check cannot pass at the stage that requires it. A12(open)→A12(final) at C11 is a latent second
  instance. The non-anchored A14 entries A4/A5/A6/A8/A9 lose their only check.
- **Class:** the `MB-4` class (a check bound to a stage at which it cannot hold), reintroduced.
  **⇒ `MB-4`'s own two recorded defects are closed, but its defect class recurs.**

### MC-3 — B1's branch selector is producer-authored and bound by nothing, and its carrier A16 is not anchor-verified

- **Raised independently by** `RC1R` (N-2) and `RC3R` (both blockers); the anchoring half was also
  recorded by the parent as an observation before reading those lanes. **Parent-confirmed.**
- The fail-closed rule is keyed solely on "the recorded `od_1_reading` in A16" (`:828`), and
  `:748` satisfies `BASELINE_ANCHOR_NOT_APPLIED` when the reading is `(b)` **and** A16 carries a
  complete supersession record.
- Parent measurement: `baseline_predicate_binding` (`:475`) and `a17_anchor_ref` (`:474`) each occur
  **exactly once** in the design — at their own definition — and are **consumed by no step and no
  predicate**. V2 is "declared but not step-bound" (`:1014`) with its implementation placed in
  **Tier 1** (`:962`); §6's Tier-0 protection statement (`:931–935`) does not disclose that
  consequence, and `OD-6`'s owner-visible list (`:1157–1161`, `O-8`) names only D-2 and the allowlist
  closure.
- A16 is committed in `S` for exactly this purpose (`:416`, `:713`) but is **excluded** from the
  anchored set (`:692`) and from C7c's re-check set (`:420`, `:743`, `:512–515`), so no step compares
  `worktree A16` against `git cat-file -p S:<A16>`.
- **Abuse paths (either one):** (i) record `od_1_reading = "b"` with a fabricated
  `owner_authorization_ref` and delta → the B1 row (conditional on `(a)`) never fires,
  `BASELINE_ANCHOR_NOT_APPLIED` passes the `(b)` branch, V2 is absent at Tier 0; or (ii) record an
  honest `(a)` at C7b, fail B1 on a widened bundle, then rewrite A16's pre-build portion to `(b)`
  before C7c and commit it in `E` — nothing fires. Either way a widened generation B is accepted and
  can be described as reproducible and non-widened.
- By the design's own words (`:818–821`) B1 is the **only** baseline-relative read-scope-widening
  detector.
- **Class:** `MB-6`. The five literal contradictions `MB-6` named are all fixed and verified; the
  **security outcome `MB-6` exists to prevent is still reachable**. **⇒ `MB-6` PARTIALLY CLOSED.**

### MC-4 — a reported final-certification lane comment has no disposition, while two surfaces assert completeness

- **Raised by** `RC4` (blocker 1). **Parent-confirmed.**
- `FC2-reproducibility-evidence.md:435–438` raises **`N-12` (identity-code ambiguity)**: three identity
  codes, two concepts, and `GENERATION_IDENTITY_COLLISION` is never defined.
- Parent measurement: `grep -rn "N-12" docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/`
  → **no output**; `GENERATION_IDENTITY_COLLISION` occurs in the design only at `:422` and `:1010` and
  is defined nowhere.
- This falsifies design §14.3 `:1482–1483` ("so that no reported finding is left without a
  disposition") and the remediation closeout §1 `:21` claim. The remediation's own completeness check
  (ledger §9 `:182`, closeout §9 `:168`) is a literal-ID grep and cannot detect a never-numbered lane
  comment.
- **Class:** `MB-1`/`MB-2` (a formal record asserting completeness it does not have).

### MC-5 — `NB-3` is not genuinely closed, and a recorded deterministic check is a false `PASS`

- **Raised by** `RC4` (blocker 2); independently found by the parent. **Parent-confirmed.**
- §5.2 `:444–445` still claims "Every failure code in the §8 table is bound to **exactly one** canonical
  stage above". Parent mechanical extraction of §8 (`:988–1014`) gives `MANIFEST_INCOMPLETE → C2, C4`
  (and §5.2's own table lists it at both C2 and C4); `RENDER_INPUT_NOT_FROZEN → C6 + re-asserted
  C7a/C7c`; `SIGNING_ENTITLEMENTS_NOT_FROZEN → C7a + re-asserted C7c`; `SIGNING_IDENTITY_DRIFT → "C9,
  A9"` (A9 is an artifact, not a stage). The same sentence's carve-out calls
  `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` "not bound to a §5.2 step" although §8 binds it to
  **C7c**; only the V1/V2 rows literally self-declare non-step-binding. §13 E-21 `:1357` repeats the
  false claim.
- Remediation `ledger.md` §9 `:188` records that mechanical binding check as "**PASS** — … no code is
  bound to more than one canonical stage". That `PASS` is contradicted by the design's own tables.
- **Class:** `MB-1` (a condition certified as closed that remains open). Materiality is **narrow**: the
  authoritative §8 table is explicit and no predicate changes, but a verification record asserts a
  check passed that did not.

## What the recertification independently CONFIRMED as sound

The wave is **not** a wholesale rejection. The parent reproduced the design's decisive factual claims
locally, read-only, and they hold:

- `codesign -d --entitlements :-` on the still-present bundle, **stdout only** = 768 bytes /
  `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` — the baseline literal.
- renderer output `.stage-b-build/StageBSandboxRunner.entitlements` = 803 bytes / `3a2c93d0…`;
  stderr-merged extraction = 994 bytes / `6bcc75cc…`; the build script's own `-dvvv … 2>&1` file =
  1861 bytes (NB-16 exact).
- `parsed(A3) == parsed(A2)` with raw bytes unequal; exactly the §5.6 three-key set; **4** read-only +
  **1** read-write entries; **no** network key; and the structural serialization proof
  (`codesign` single-line `https://` DOCTYPE vs `plistlib` multi-line `http://`).
- `stage-b-build-app.sh` and `stage-b-render-entitlements.py` behave exactly as the design's C7a/C7c,
  RD-1, NB-4 and NB-16 claims require; the real `host-discovery.json` has
  `python_dependency_roots = []`, two `tool_dependency_roots`, `roots.model = None`, and unread
  `signing`/`tools`/`schema_version`/`status` fields.
- The v2-receipt provenance chain (`macos-stage-b-c2-v2-receipt.md:54–59`, `:75`, `:117`) is exact —
  and its recorded command is **stdout-only**, which is precisely A3's specified byte stream.
- The plan baseline-row history matches the design's corrected account (rev-1 zero occurrences;
  rev-2/3 two rows including the codesign-extraction row; qualifier and extraction row dropped at
  rev-4, not rev-9).
- V1 has no host surface (`verify-stage-b-sandbox.py:438–454` is a hard `NEEDS_WORK` stub, no CLI
  app/bundle argument, `derive_stage_b_v3_verdict` test-only) and `ENTITLEMENT_ALLOWLIST_VIOLATION`
  is implemented nowhere (the real check is a four-key **denylist**) — both honestly disclosed.
- The certification chronology is truthful throughout; no failed certification is described as passed
  or survived; the `PASS` enumeration is accurate.
- The integrity anchor is real, correctly owned and non-circular; the design asserts no self-hash.
- **No security predicate was relaxed by the remediation.** It is textually a strengthening revision;
  MC-3's defect is that the strengthened predicate's **enforcement** is discretionary and unprotected.

## Non-blocking comments (union, deduplicated)

- **NB-A (parent).** §5.2 `:444–445`'s binding-invariant prose and §14.3/§13 E-21's companion claims —
  see MC-5 (recorded as material in the narrow "false `PASS`" sense; the underlying binding semantics
  do not change).
- **NB-B (parent + `RC1R`).** §5.5 mode 2 (`:580–582`) requires A12's non-satisfaction field to carry
  the owner-visible delta **unconditionally**, so under OD-1(a) — where no supersession and no delta
  exist — §5.5 and §5.3's A12 row disagree. A12 is explicitly non-load-bearing and is consumed by no
  predicate; the failure direction is conservative.
- **NB-C (`RC2`).** A11 is created at C10 but must digest A12(final), which is finalized at C11;
  A12's "consumer" bookkeeping contradiction (`:494` lists "C11 collision check" vs `:502` "the only
  artifact without a consumer is A12"); the §5.7.4 retention audit's path-based evasion channel; "the
  run ledger" is still not disambiguated; C7a's gate wording; §5.4 step 4's "[a] real trigger" is
  unreachable because C5 already fails closed; §5.7.2's "VERBATIM" characterisation of C12's parent rule
  is literally inaccurate.
- **NB-D (`RC1R`).** §15's vocabulary token `RETAINED_APPLIED` (`:1568`) vs A16's literal
  `RETAINED_APPLIED_AS_B1` (`:474`); §1 `:125`'s "plan `:40` unchanged at every revision" is the
  shorthand §13 E-4 corrects; the OD-1(a) baseline field is not named; the closeout labels `d38a1a3f` a
  "design-amendment commit" rather than "the commit that introduced the final design" (the explicit
  label is in the remediation ledger §12).
- **NB-E (`RC3R`).** §5.5 `:585` still cites "§27 rule 4" as binding A16's content, but spec §27 rule 4
  (`:1135–1137`) binds the `execution_mode` value across named surfaces and the token "load-bearing"
  does not occur in the spec (parent-verified: `grep -c "load-bearing" <spec>` = 0) — the remediation
  neither enumerated nor dropped the citation (`O-2` asked for one of those); §6 `:933` calls B1 "the
  strongest of the three" without the A3-producer-authorship qualifier; §5.5 `:567`'s
  "machine-enforced" vs §7 `:961`'s "New code: none"; §3 findings 18/20/21/23 and D-5 are not carried
  into §9's R1–R14 table.
- **NB-F (`RC4`).** The remediation closeout §5 `:77–79`'s NB tally (13 `FIX_NOW` / 1 `DISCLOSE_ONLY` /
  1 `PARK`) disagrees with the design §14.3 table (14 `FIX_NOW` / 0 `DISCLOSE_ONLY` / 1 `PARK`; the
  `DISCLOSE_ONLY` is `O-7`, double-booked); `NB-16` is fixed inline but appears in no disposition table
  while the design rules that the `NB` namespace is defined by the closeout "and nowhere else"; `O-1`'s
  residual unqualified "Require" at `:528`; `O-4`'s step-6 coverage claim is only partly supported;
  E-20's source mis-attribution.
- **NB-G (parent).** Design header `:21` reads "in remediation" for the generation-3 row while §15 `:1547`
  states `…_REMEDIATION_READY_FOR_RECERTIFICATION`; the row describes the generation as of the design's
  own (pre-closeout) commit, which is the only commit that can carry the authoritative anchor.

## Required report fields

| Field | Value |
|---|---|
| `RC1_VERDICT` | `NOT_CERTIFIED` (accepted lane `RC1R`; the first RC1 was rejected on a write-scope violation) |
| `RC1_MEMO_COMMIT` | `9966181` (`99661816de0cbd3bcbe7d01599912c7056ce9cc9`) |
| `RC2_VERDICT` | `NOT_CERTIFIED` |
| `RC2_MEMO_COMMIT` | `5002017` (`500201735c62925a71bb38602d0448ea61c7a74b`) |
| `RC3_VERDICT` | `NOT_CERTIFIED` (accepted lane `RC3R`; the first RC3 was rejected on a write-scope violation) |
| `RC3_MEMO_COMMIT` | `447822d` (`447822d3b728630ba6379ac1882c40e96a74a169`) |
| `RC4_VERDICT` | `STATE_AND_REMEDIATION_NOT_CERTIFIED` |
| `RC4_MEMO_COMMIT` | `f1d6b6d` (`f1d6b6d4589e02da8c69760aab74e13e3b973839`) |
| `PARENT_INDEPENDENT_CHECK` | **FAIL** |
| `MATERIAL_BLOCKERS` | `MC-1` (A14↔A17 mutual digest cycle ⇒ `S` uncreatable ⇒ `MB-5` not closed); `MC-2` (A14 re-verified at C10 after A16 rewritten at C7c ⇒ `MB-4` class reintroduced); `MC-3` (producer-authored, unbound `od_1_reading` + unanchored A16 ⇒ B1 droppable ⇒ `MB-6` partially closed); `MC-4` (`FC2 N-12` undispositioned while the record asserts completeness); `MC-5` (`NB-3` not closed and a false recorded `PASS`) |
| `NON_BLOCKING_COMMENTS` | `NB-A`…`NB-G` above |
| `PRIOR_MB1_TO_MB7_CLOSURE` | **NOT_CONFIRMED** — `MB-1`, `MB-2`, `MB-3`, `MB-7` CLOSED; `MB-4` its own defects CLOSED but the class recurs (MC-2); **`MB-5` NOT CLOSED (MC-1)**; `MB-6` PARTIALLY CLOSED (MC-3) |
| `RD1_TO_RD7_CLOSURE` | **NOT_CONFIRMED** — `RD-1`/`RD-3`/`RD-5`/`RD-6` CLOSED, `RD-2` and `RD-7` PARTIALLY CLOSED (MC-2 / MC-1), `RD-4` CLOSED in structure |
| `FINAL_DESIGN_CERTIFICATION_STATUS` | **`NOT_CERTIFIED`** — the remediated design at `e241d4ee…` (blob `1454b464…`, sha256 `60a96dc0…`, 1593 lines) does **not** close the prior blocker set and introduces new material defects; it must not be treated as certified, as an attested state, or as ready for owner approval |

## `FORMAL_GATE0_STATE_AFTER_RECERTIFICATION` (unchanged by this certification)

- Maturity: `M3_SYNTHETIC_READY`
- Stage B: **`NEEDS_WORK`**
- `C12`: **`NOT_OBSERVED`**
- Live v3 signed probe: **`NOT_EXECUTED`**
- Stage-B `CERTIFIED_CANDIDATE_SHA`: **does not exist**
- Gate promotion: **`NOT_PROMOTED`**

## `OWNER_DECISIONS_STILL_REQUIRED`

`OD-1`, `OD-2`, `OD-3`, `OD-4`, `OD-5`, `OD-6`, `OD-7`, `OD-8`, `OD-9` — **all nine remain undecided**.
This certification takes none of them. `OD-1` in particular remains open: the design makes both branches
unambiguous, and the evidence continues to support the recommended `OD-1(a)` reading (the v2-receipt
provenance chain is primary and no `plistlib` output can produce the baseline digest) — but **MC-3 must
be resolved before a decision on `OD-1` can be relied upon**, because the design currently lets a
producer elect the `OD-1(b)` branch and thereby disable the baseline-relative predicate.

## Authorization status after this certification

- `IMPLEMENTATION_AUTHORIZED`: **NO**
- `LIVE_PROBE_AUTHORIZED`: **NO**

No remediation generation was opened. No blocker was repaired. The blocker set above is recorded and
preserved.

The remediation's write boundaries verified in this closeout: the design under review,
`COORDINATOR_STATE.md`, the C² spec, the v3 plan, `CANONICAL_CONTRACTS.md`, all runtime/source/test/
schema/script/macOS surfaces, the three historical run directories, and canonical `main` are all
byte-unchanged by this turn.

**END_SYNC_STATUS:** recorded in the run ledger §11 after the post-push fetch/compare. `main` is
unchanged at `e551bec3…`; the controller branch is pushed non-force and verified equal to its remote.
