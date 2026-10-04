# LANE-F — LOCAL-SPEC DEFECT INTERACTION MATRIX (REVIEW-ONLY)

**Run:** `run-20260920-gate0-build-output-identity-architecture-review`
**Lane:** `LANE-F-local-defect-interaction`
**Task:** classify how the chosen build-output-identity architecture INTERACTS with each of the
eighteen parent-adjudicated material blocker groups `P-MB-1`…`P-MB-18`.
**Write mode:** `REVIEW_ONLY`. Exactly one file written (this memo).
**Verdict:** `LANE_F_COMPLETE` (§13).

---

## 1. Preflight tuple (mandatory first action)

Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-F`

| Item | Required | Observed | Verdict |
|---|---|---|---|
| `git rev-parse HEAD` | `59b8bfaeeab9aa74763543755c38ca4384102687` | `59b8bfaeeab9aa74763543755c38ca4384102687` | **MATCH** |
| `git rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-F-local-defect-interaction` | identical | **MATCH** |
| `pwd` | the lane worktree above | identical | **MATCH** |
| `base_sha` | `59b8bfaeeab9aa74763543755c38ca4384102687` | equal to `HEAD` | **NO STOP** |

No `LANE_F_BLOCKED` condition arose at preflight. The canonical worktree
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0` was **never written**; it was read only, and only
inside `.stage-b-build/` (permitted) and `scripts/` (read-only inspection).

---

## 2. Model / reasoning declaration (with observable evidence basis)

**Intended** (spawn contract): provider `deepseek-official`, model `deepseek-flash`, reasoning `high`.

**Effective — VERIFIED.** Three independent observable bases agree:

1. This session's own DSH descriptor record, decompressed and read:
   `zstd -d -c ~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/7633127c-8d93-41d7-9392-3ce7c49c42be/session.v3.jsonl.zstd | grep -o '"agentModel":"[^"]*"|"agentReasoningEffort":"[^"]*"|"agentProvider":"[^"]*"'`
   → exactly one occurrence each of `"agentModel":"deepseek-flash"`, `"agentProvider":"deepseek-official"`,
   `"agentReasoningEffort":"high"` (`MEASURED`).
2. Supported runtime config `~/.dsh/settings.yaml` →
   `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`
   (`MEASURED`).
3. Harness environment exposes no `DSH_*` model/reasoning variable: `env | grep -i '^DSH'` returned only
   `DSH_HOME`, `DSH_SESSION_ID`, `DSH_SHELL`, `DSH_WEB_URL` (`MEASURED`). This limit is the same one
   FR3/LANE-D recorded; the session descriptor plus the config file are the available supported metadata.

**No `MODEL_VERIFICATION_BLOCKED`.** **No `ESCALATION_REQUIRED`:** the work is `high`-reasoning scope
(architecture interaction + evidence reconciliation) and is within the assigned level.

---

## 3. Assigned read/write scope (as executed)

| Surface | Access |
|---|---|
| The 774-line spec (read only, never modified) | READ |
| Final-review closeout / ledger / FR1–FR4 lane memos | READ |
| Canonical `docs/gates/gate0/rulings/` (existence check) | READ |
| Canonical `scripts/stage-b-render-entitlements.py`, `scripts/verify-stage-b-sandbox.py`, `scripts/stage-b-discover-host.py`, `scripts/stage-b-signed-controller.py` | READ |
| Canonical `.stage-b-build/` retained Stage-B artifacts | READ (permitted) |
| This lane memo | WRITE (only file) |
| `git add <memo>` + `git commit` on the lane branch | WRITE (only git writes) |

Not done: no push, no branch creation, no `main` touch, no nested delegation, no build/sign/`codesign`
mutation, no `swift build`, no live probe, no network, no provider call, no model download, no dependency
install, no protected media, no spec/audit/contract/plan/code/test/schema edit, **no local defect fixed**.

---

## 4. Files inspected

| Path | Purpose |
|---|---|
| `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (774 lines) | the frozen subject; §§3–15 read in full |
| `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` | `P-MB-1`…`P-MB-18` with classifications and line refs |
| `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/ledger.md` | §7 adjudicated blocker table with exact spec lines |
| `docs/agent-runs/…/lanes/FR1-graph-ordinal-chronology.md` | ordinal model, `V-4`, `→` overload, `S7` SHA home |
| `docs/agent-runs/…/lanes/FR2-owner-ruling-authority-b1.md` | owner-ruling/dedup/default-lifecycle/`STANDING`/dead codes |
| `docs/agent-runs/…/lanes/FR3-security-verifier-independence.md` | deepest `P-MB-14`/`U-12` analysis, `MACHINE` classification, `N8`/§12.2 gate |
| `docs/agent-runs/…/lanes/FR4-privacy-completeness-record-honesty.md` | privacy field class, instrument overclaims |
| `scripts/stage-b-render-entitlements.py`, `scripts/verify-stage-b-sandbox.py`, `scripts/stage-b-signed-controller.py`, `scripts/stage-b-discover-host.py` | measurement surface for `P9`/`P10`/`P16`/`P18` and the privacy surface |
| `/Users/yusuf/.dsh/settings.yaml`, own session `session.v3.jsonl.zstd` | model/reasoning verification |

---

## 5. Evidence: commands and observed results

Every empirical claim below is `MEASURED`; commands were run read-only.

| # | Claim | Command (canonical worktree unless noted) | Observed | Class |
|---|---|---|---|---|
| E1 | Authority/ruling home does not exist | `ls docs/gates/gate0/rulings/` | `No such file or directory`; `git ls-files docs/gates/gate0/` → only `COORDINATOR_STATE.md` | MEASURED |
| E2 | `.stage-b-build/` is untracked | `git ls-files .stage-b-build \| wc -l`; `git status --porcelain` | `0`; `?? .stage-b-build/` | MEASURED |
| E3 | `.stage-b-build/` is **not** gitignore-excluded | `git check-ignore -v .stage-b-build/designated-requirement.txt` | no output → `NOT_IGNORED_BY_GITIGNORE` | MEASURED |
| E4 | A designated-requirement capture exists on disk | `ls .stage-b-build/` | includes `designated-requirement.txt` (396 bytes) | MEASURED |
| E5 | That DR capture embeds a human-readable leaf CN carrying an email address and a 10-char team id | `python3` shape-classifier over the file (values masked; nothing transcribed) | `CN_HAS_EMAIL_AT=True`, `CN_CONTAINS_TEAMID_PAREN=True`, `CN_LENGTH_CHARS=48` | MEASURED |
| E6 | The signed bundle embeds its signature | `ls .stage-b-build/StageBSandboxRunner.app/Contents/` | `Info.plist`, `MacOS`, `_CodeSignature` (`CodeResources` present) | MEASURED |
| E7 | The verifier CLI has **no** app/bundle argument | `grep -n "add_argument" scripts/verify-stage-b-sandbox.py` | `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface` — **no bundle/app input** | MEASURED |
| E8 | `ENTITLEMENT_ALLOWLIST_VIOLATION` is absent from all Python | `grep -rn "ENTITLEMENT_ALLOWLIST_VIOLATION" --include=*.py .` | no matches (confirms §12.3 L669) | MEASURED |
| E9 | The renderer's write-root rule is `--output-root or roots.output` | `grep -n "output" scripts/stage-b-render-entitlements.py` | `root=a.output_root or d.get("roots",{}).get("output")` (L24) | MEASURED |
| E10 | The signer-inspection path already reads `codesign -dvvv` | `grep -n "codesign" scripts/stage-b-signed-controller.py` | `-dvvv` at L163, `-d -r-` at L164, `-d --entitlements :-` at L165 | MEASURED |
| E11 | Spec spot-check lines resolve as cited | `sed -n` on the listed lines (lane worktree) | L74/76/77, L146, L163, L166, L199, L207, L209, L286, L332, L338, L343, L344, L358, L500, L651, L746, L760–761 all read as cited | MEASURED |

`EDITORIAL_INFERENCE` items are labelled as such in §6–§10 and are not presented as measurements.

---

## 6. The governing design principle, made operational

The task fixes three non-collapsible principles. I restate them as the **three conjuncts a
build-output-identity architecture must satisfy**, because the classification of `P-MB-14` and of the
new defects turns on which conjunct each architecture class supplies.

| Conjunct | Statement | What satisfies it |
|---|---|---|
| **(A) PATH ≠ IDENTITY** | A producer-authored path is not identity | The measurement target must be selected by a verifier-owned constant/seal, **not** by `S3`'s producer-authored output root (spec L286 uses exactly that path) |
| **(B) DIGEST = IDENTITY OF MEASURED BYTES** | A verifier-computed digest is identity only for the bytes actually measured | Requires an **independent expected identity** to compare against; `S9`'s clause "equals the verifier's own read of that same bundle" (L286) compares a verifier value to a verifier value and therefore supplies none |
| **(C) RETENTION ⇒ RE-MEASURABILITY** | A later auditor can re-measure only if the bytes remain durably retained | Requires the bundle bytes at a retained home resolvable by `P11`/§7.4 (L288, L347–358) |

**Consequence for `P-MB-14`.** The defect is closed only when an identity is *assigned at build
completion* (before the `N4`→`N5` swap window can be used), *recorded as a retained value*, and *consumed
by a rewritten `P9`*. An architecture that only names the bundle at `N5` still measures a
verifier-value-against-verifier-value pair and remains self-referential.

---

## 7. `P-MB-14` under each architecture class (the anchor analysis)

| AC | Apparatus | (A) path≠identity | (B) independent expected identity | (C) retained re-measurable | `P-MB-14` outcome | Drives |
|---|---|---|---|---|---|---|
| **AC-1** new `BUILD_OUTPUT_SNAPSHOT` node + new stage/sub-stage after `N4` | new node (e.g. `S14`) written at a new `N4b`, digest recorded forward | YES — `P9` binds to `S14`, not to `S3`'s root, once `P9` is rewritten | YES — `S14`'s digest is independent of `S9`'s read | YES if `S14` is a tracked path in `S13`'s tree | **`STRUCTURALLY_ELIMINATED`** (conditional on the `P9` rewrite + tracked-blob identity home) | `P-MB-14` |
| **AC-2** redefine `S9` in place as the identity-bearing snapshot | no new node, no new ordinal; `S9` semantics change | PARTIAL | **NO** as default: `S9` is still created at `N5` (L99, L163), so the identity is assigned at measurement time, not at build completion; the `N4`→`N5` swap window (L332–333) stays open and `S9`'s clause stays self-referential | YES | **NOT eliminated — `CHANGED_BY_NEW_ARCHITECTURE`** | `P-MB-14` |
| **AC-3** split `N4` into `N4` + `N4b` (verifier seal), second content-addressed commit | build output sealed by a verifier commit before `N5` | YES | YES | Only if the bundle bytes are also retained; otherwise the seal is digest-only | **`STRUCTURALLY_ELIMINATED`** (conditional), but see §10/AC-3 for two new local defects it creates | `P-MB-14` |
| **AC-4** sealed-build-destination (build writes into a verifier-owned sealed destination; the snapshot **is** the build output) | fixed verifier-owned destination constant | YES only if `P9` is re-derived from the sealed-destination constant; **as written `P9` still derives from `S3`'s producer root (L286, L651)** | YES — the destination is fixed before the build | **NO** — §7.4 (L358) says `.stage-b-build/`/scratch/build-products are "never an acceptable home", so the sealed destination is not a resolvable retained home | **`STRUCTURALLY_ELIMINATED`** (conditional on the `P9` rewrite), with a mandatory retention repair | `P-MB-14` |
| **AC-5** retained-manifest-only (no bytes retained; the manifest is the identity home) | manifest of digests only | YES | YES at `N5` only | **NO** — no bytes remain, so no later auditor can re-measure (principle C) and §7.4's branch (a) cannot resolve the bundle | **NOT eliminated — `REQUIRES_SEPARATE_DECISION`** (owner `OD-9`/`R10`, L746) | `P-MB-14` |

**Direct answer to the anchor question.** `P-MB-14` is `STRUCTURALLY_ELIMINATED` **only under AC-1
(with a tracked-blob identity home), AC-3, and AC-4** — the classes that actually give the bundle a
verifier-assigned identity that exists *before* `N5` measures it and that is *retained*. It is **not
eliminated under AC-5** (identity but no retained bytes ⇒ principle (C) unmet ⇒ `OD-9`/`R10` remain live,
L746) and **not eliminated under AC-2** as class-defined (identity assigned at `N5` ⇒ principle (B)
unmet ⇒ the `S9` clause stays self-referential, L286/L500–501). Each of AC-1/AC-3/AC-4 closes the defect
**only if `P9` is also rewritten** to bind to the new identity rather than to `S3`'s producer-authored
output root; without that rewrite the defect changes form but survives under every class.

---

## 8. The 18-row classification table

Dominant classification column = the classification under the architecture class that most plausibly
becomes the chosen one; the `AC` column names what drives it.

| # | One-line defect | Classification | AC class | Justification | Spec lines (closeout) |
|---|---|---|---|---|---|
| **P-MB-1** | `I-1` unsatisfiable for `S1`/`S2`/`S3`: same-ordinal mutual independence is declared (L199, L206–209) while `S2` is rendered from `S1` (L160) and consumes `S3`'s recorded output-root value (L93, L195) | **`CHANGED_BY_NEW_ARCHITECTURE`** | AC-1 (also AC-3) | A new node at a new ordinal needs a new ordinal group, so the §4.3 assignment is rewritten and §3.4's "10 groups" (L146) and "14 nodes/9 stages" (L140–142) change; the local repair must be rewritten with new ordinals and line refs. Defect not eliminated: the `S2`←`S3` and `S2`←`S1` edges persist independent of the build-output architecture | 199, 206–209, 160, 195, 93, 237, 146, 204, 693–694 |
| **P-MB-2** | Second same-ordinal edge `S6 → S5` via `supersedes`, both ordinal 1 | **`UNCHANGED_LOCAL_FIX`** | none (no AC) | `S5`/`S6` are owner-authored strictly prior to `S0` (L95–96, L429); every AC class operates at/after `N4`, so the `S5`/`S6` ordinal pair is positionally untouched. FR1's fix (raise `ord(S6)` or narrow L201's "identity" clause) stands verbatim | 199, 409, 456–457, 399 |
| **P-MB-3** | `V-4` not mechanically evaluable (28 of 41 consumer entries name ordinals-less things) and blind to the two edges that matter; `MC-5` false-`PASS` class | **`CHANGED_BY_NEW_ARCHITECTURE`** | AC-1 | A new node adds new `Consumed by` cells and a new `ord(consumer) > ord(consumed)` obligation over an enlarged ordinal set, so `V-4`'s domain and expected result must be re-derived; the fix must be rewritten (and `V-4` must additionally cover the new snapshot-binding edge, which is not a `§3.1` cell at all) | 693, 199–201, 206–209, 97, 91, 95, 457 |
| **P-MB-4** | `→` used in two opposite senses: "bytes depend on" (L200–201) vs creation order (L224, L237, L338) | **`UNCHANGED_LOCAL_FIX`** | none (no AC) | The overload is a notation defect at L200/L224/L237/L338/L692. Every AC class adds *more* arrow chains (e.g. `S8 → S14`), so the defect becomes more prevalent but its form and fix are unchanged. No architecture class can eliminate an ambiguous symbol | 200–201, 224, 237, 338, 692 |
| **P-MB-5** | `S7`'s commit SHA has no resolvable home: `P11` (L288) and §7.4 (L347–358) have no commit-object arm; `S7`'s consumer cell and `N6c` omit `S10` | **`UNCHANGED_LOCAL_FIX`** | AC-3 and AC-4 (worsening only) | Precisely answered: the new object gives `S7`'s SHA **no** home. A **commit**-object reference still has no arm under `P11`/§7.4. AC-1/AC-2 add a *blob/path* identity that **can** resolve through `P11` arm (A)/§7.4 branch (a) — so they are neutral. **AC-3 adds a second content-addressed commit whose SHA reproduces the identical homeless class**, and **AC-4 adds a third homeless reference class** (a sealed destination that §7.4 L358 declares "never an acceptable home"). The required fix is therefore the same local one (add a commit-object/subject arm and name `S10` in `S7`'s cell and `N6c`) | 97, 107–109, 190, 192, 315–318, 288, 347–358 |
| **P-MB-6** | No candidate-identity/dedup rule and no multi-ruling precedence; `P1`'s "exactly one admissible candidate" is unsatisfiable, `OD-1(b)` unreachable | **`UNCHANGED_LOCAL_FIX`** | **none — no AC can touch it** | `P1`'s candidate domain is `(authority path × commits strictly prior to S0)` (L278, L421–422). Every AC class creates artifacts at/after `N4`, i.e. **after** the candidate domain is closed; no build-output object can change how many ruling candidates the enumeration yields or add a dedup key. The defect is a resolution-model rule, closable only by a dedup/precedence rule over pre-`S0` history | 278, 421–425, 489–490, 432, 409 |
| **P-MB-7** | The "no valid ruling" default has no representable lifecycle; `N1`'s fail-closed column contradicts `P2`/§9.4's continue-and-apply-B1 | **`UNCHANGED_LOCAL_FIX`** | **none — no AC can touch it** | The defect is `S5`'s unconditional presence (L95, L112) plus `N1`'s (write `S4`) / `P2`'s (continue with B1) contradiction (L156, L159, L279, L446–450). `S5` is owner-side and pre-`S0`; a build-output identity cannot make `S5` conditional or resolve `N1`'s abort-vs-continue, because the build (`N4`) is downstream of the stage in question | 93, 95, 112, 141, 156, 159, 279, 446–450, 278, 285 |
| **P-MB-8** | `STANDING` simultaneously admitted by `P1`(ii) and forbidden by §9.8 | **`UNCHANGED_LOCAL_FIX`** | **none — no AC can touch it** | A pure ruling-vocabulary contradiction between L278/L592/L402/L411/L416 and §9.8 L504–511. Orthogonal to every build-output architecture. Note the policy question `OPEN-B2` is owner-owned, but the *defect* is the text inconsistency and is locally closable by removing `STANDING`'s admission from `P1`'s text in the currently-declared direction | 278, 592, 402, 411, 416, 282, 504–511, 658 |
| **P-MB-9** | Zero candidates maps to two codes; `OWNER_RULING_NOT_PRIOR` and `OWNER_RULING_SCOPE_MISMATCH` are dead under `P1`'s own filters | **`UNCHANGED_LOCAL_FIX`** | **none — no AC can touch it** | Entirely inside the `P1`/§11.1 vocabulary (L583, L587, L590–592, L650, L704). No build-output architecture adds or removes a ruling code, and `V-11`'s "zero gaps" obligation is unaffected by the snapshot | 583, 587, 590–592, 650, 704, 700, 619–621, 145 |
| **P-MB-10** | `P16`'s permitted entitlement-key constant is never declared, so `OD-1(b)`'s mandatory value-level anti-widening control is uncomputable | **`UNCHANGED_LOCAL_FIX`** | none (no AC) — with a **trap** | Direct answer: the permitted key set is a **security-policy constant**, not a property of the measured bundle. The snapshot changes what `P16` is evaluated *over* (`S8`, i.e. the measured bundle) but not the fact that the authority set is undeclared. Declaring it is a local text act. **Trap (new defect, §10/AC-1):** the new snapshot tempts a "define the permitted set as the key set of the frozen `S2`" resolution — that would define the control by the producer's own render output and reintroduce exactly the producer-election channel `P16` exists to block | 293, 459–461, 606, 656, 285 |
| **P-MB-11** | Owner-authored `baseline_value` nominally consumed by `P8`, which compares the literal constant; nothing binds them | **`UNCHANGED_LOCAL_FIX`** | none (no AC) | `P8` is a byte-exact digest equality against `c6e5d058…` over `S8` (L285). Binding the snapshot gives `S8` a firmer provenance but does **not** bind `baseline_value` to the constant or remove the field; the `I-7`/`I-10` fork at L407 vs L285/L291 is untouched | 407, 285, 291, 262, 418 |
| **P-MB-12** | `MACHINE` vs `MACHINE (Tier-1)` labels dishonest/inconsistent; `P7` uses an undefined third label; `V-11` unsatisfiable | **`CHANGED_BY_NEW_ARCHITECTURE`** | AC-1 (also AC-3, AC-4) | The architecture introduces at least one **new predicate** (snapshot identity equality / bundle-to-snapshot binding) that must be labelled, and it changes what `P9`/`P18` measure, so `P9`/`P18`'s existing `MACHINE (Tier-1)` rows and `V-11`'s expected result must be re-derived with new line refs. The honesty defect itself is not eliminated and `V-11` remains unsatisfiable (`P17`, `P19`, L619–621). **Tier answer:** the *identity-equality* arm is Tier-0 when the snapshot is a tracked blob and the digest is recorded (a pure `git`/digest comparison); the *binding* arm that actually closes `P-MB-14` is **Tier-1**, because §12.3 measures that "the verifier CLI has no app/bundle argument" (L669) and §12.2 #3 is a prerequisite row (L651) — so `P9` is, and remains, Tier-1 | 269–274, 278–296, 284, 650, 667–669, 700, 619–621 |
| **P-MB-13** | `N8`/§12.2 incomplete and direction-blind; prerequisite #10 vacuous; `P10`/`P18` have no prerequisite row; `TARGET_SAFETY_NOT_VALIDATED` has no producer | **`CHANGED_BY_NEW_ARCHITECTURE`** | AC-1 (also AC-3, AC-4) | **Yes — the snapshot adds a REQUIRED new §12.2 prerequisite row.** Named row: **"Verifier-sealed build-output snapshot: `S8`/`S9` are measured from the sealed build output whose identity is recorded before measurement, and the measurement target is a verifier-owned constant, not `S3`'s output root"** (machine check: seal + record, then a deliberately swapped bundle ⇒ the new snapshot-mismatch code; expected non-zero/fail-closed). It must be inserted into L647–658, which renumbers #10 and changes L617/L658 refs. `P10`/`P18` still need their own rows | 658, 504–511, 278, 123–131, 287, 295, 609, 163, 617, 643–645 |
| **P-MB-14** | `P9` cannot bind `S8`/`S9` to the artifact produced by `N4`; no node/retained home carries the built bundle's identity | **`STRUCTURALLY_ELIMINATED`** | **AC-1** (also AC-3, AC-4) — with the per-AC split in §7 | The new node gives the bundle a verifier-assigned, retained identity that exists before `N5` measures it, so `P9`'s binding has a real referent, `S9`'s clause stops being self-referential, the §7.2 swap window (L332–333) becomes detectable, and §9.7's claim (L500–501) becomes supportable — **conditional on rewriting `P9` off `S3`'s producer root**. NOT eliminated under **AC-5** (`REQUIRES_SEPARATE_DECISION`: no retained bytes ⇒ `R10`/`OD-9` live, L746) and NOT eliminated under **AC-2** (`CHANGED_BY_NEW_ARCHITECTURE`: identity still assigned at `N5`) | 286, 93, 746, 332–333, 651, 500–501 |
| **P-MB-15** | §10.3's ledger loophole: forbids any raw-discovery digest in any tracked artifact, then permits the (tracked) generation ledger to record one | **`UNCHANGED_LOCAL_FIX`** | none (no AC) | The loophole is about **raw discovery** bytes (L542–543, L552–554, L702). No build-output architecture changes what the generation ledger may record about discovery. Retention of the *built* bundle is a different object and does not resolve the L552-vs-L553 contradiction | 542–543, 552–554, 702 |
| **P-MB-16** | §10.4 retains the designated-requirement form (which can embed the leaf CN) and the team identifier while the same subsection forbids them | **`UNCHANGED_LOCAL_FIX`** | AC-1/AC-3/AC-4 (constraint coupling, not change) | **The snapshot does not itself introduce the exposure, but any AC that retains the bundle bytes widens the same surface.** `MEASURED`: the built bundle embeds `Contents/_CodeSignature/CodeResources` (E6), and the DR capture carries `certificate leaf[subject.CN] = "…"` with an email address and a 10-char team id (E5). So retaining the bundle retains a CN/email/team-id-bearing signature, and `codesign -dvvv` (already invoked by the signer-inspection path, E10) surfaces the CN directly. **Verdict: `P-MB-16` is not subsumed and not made materially *more* severe in kind — it is the same field class — but it becomes a live BLOCKING constraint on the retention design** (the snapshot's retained home must be digest-manifest-only, or §10.4/`V-12` must be rewritten). The identity scheme does not decide whether the bundle is retained, so the defect's own form is unchanged | 558, 569–575, 295, 701 |
| **P-MB-17** | Residual `I-10`/`V-10` violations; `P17` uncoded; `S6` home unspecified; producer-chosen generation identity is an election channel | **`CHANGED_BY_NEW_ARCHITECTURE`** | AC-1 (also AC-2/AC-3/AC-4/AC-5) | **Direct answer: the new node's required fields must be consumed or they create NEW `I-10` violations.** Consumed: the bundle **digest** (by the new snapshot-binding predicate) and the **`S7`-style forward home** where applicable. **Unconsumed as architecture-generic fields: the retention home and the retention policy** — nothing in §6 today consumes a retention field, because `P11` (L288) resolves *references* and §7.4 (L352–358) is a **rule**, not a predicate. Also unconsumed unless `OD-9` is decided: the bundle identity itself under AC-5, and the sealed-destination constant under AC-4 (a verifier constant consumed by `P9` only *if* `P9` is rewritten). `V-10`'s method (non-empty cell naming an existing predicate, L699) would pass a merely-declared retention field, so the violation is invisible to the spec's own instrument | 93, 399–413, 418–419, 294–296, 283, 287, 608–609, 112, 278 |
| **P-MB-18** | Verification-instrument and record-honesty overclaims (`V-12` has no instrument; `V-14`–`V-16` not static checks; §2.2 L74 assigns sub-stages to `N8`) | **`CHANGED_BY_NEW_ARCHITECTURE`** | AC-1 | The new stage/node/predicate needs its own instrument in §13, and §2.2's C-1 row (L74) — already wrong, since it assigns the three sub-stages to `N8` while L166/L178–179 make `N8` write nothing — acquires another artifact/stage to mis-assign. `V-12`/§13's "static, deterministic, read-only" preamble (L685–686) is additionally strained by the new behavioural seal check. The overclaim class is not eliminated | 685–686, 701, 693–705, 706, 74, 166, 696, 103, 262 |

---

## 9. Summary counts

Counts use each row's **dominant** classification from §8. The assignment is a partition of the 18
groups (11 + 6 + 1 + 0 = 18), and the classes are mutually exclusive.

| Classification | Count | Defect ids |
|---|---|---|
| `UNCHANGED_LOCAL_FIX` | **11** | `P-MB-2`, `P-MB-4`, `P-MB-5`, `P-MB-6`, `P-MB-7`, `P-MB-8`, `P-MB-9`, `P-MB-10`, `P-MB-11`, `P-MB-15`, `P-MB-16` |
| `CHANGED_BY_NEW_ARCHITECTURE` | **6** | `P-MB-1`, `P-MB-3`, `P-MB-12`, `P-MB-13`, `P-MB-17`, `P-MB-18` |
| `STRUCTURALLY_ELIMINATED` | **1** | `P-MB-14` |
| `REQUIRES_SEPARATE_DECISION` | **0** | — |
| **Total** | **18** | |

**`P-MB-14` sensitivity by architecture class** (the single row whose classification is not fixed):

| AC class | `P-MB-14` classification | Counts impact |
|---|---|---|
| AC-1 | `STRUCTURALLY_ELIMINATED` | 11 / 6 / 1 / 0 |
| AC-2 | `CHANGED_BY_NEW_ARCHITECTURE` | 11 / 7 / 0 / 0 |
| AC-3 | `STRUCTURALLY_ELIMINATED` | 11 / 6 / 1 / 0 |
| AC-4 | `STRUCTURALLY_ELIMINATED` | 11 / 6 / 1 / 0 |
| AC-5 | `REQUIRES_SEPARATE_DECISION` | 11 / 6 / 0 / 1 |

**Observation.** The architecture can *eliminate at most one* of the eighteen groups. The other
seventeen are either invariant under every AC class (eleven) or must have their local fix **rewritten**
(six). **No architecture class removes the need for the local remediation pass.**

---

## 10. NEW LOCAL DEFECTS INTRODUCED BY THE ARCHITECTURE

This is the operative part of the memo: what each AC class breaks if the architecture lands without the
corresponding repair. Cited to ordinals, rules, and spec lines.

### AC-1 — new `BUILD_OUTPUT_SNAPSHOT` node (`S14`) + new stage/sub-stage after `N4`

1. **Count contradiction.** `§3.4` declares 14 nodes / 9 stages / 10 ordinal groups (L140–142, L146).
   A new node makes 15, a new stage makes 10, a new ordinal makes 11. `V-1` (L690) expects 14, `V-2`
   (L691) expects 9, and L146's "10 groups" is contradicted. `§15` (L760–761): "a future revision must
   not add a node or a failure code without naming what it replaces" — so AC-1 must name the node/code
   it replaces or accept a size/scope exception.
2. **New same-ordinal hazard.** If the new node shares an ordinal with `S7` (ord 4), the snapshot and the
   anchor become same-ordinal neighbours reaching the same build bytes, and `I-1`'s same-ordinal ban
   (L206–209) must be checked explicitly. If instead the new node takes ord 5, then `S8`/`S9` (currently
   ord 5) **must both move to ord 6**, shifting `S11`/`S12`/`S10`/`S13` to 7/8/9/10 and changing L199,
   L146, and the ordinal column of every §3.1 row. **This is a mandatory renumber, not an addition.**
3. **New homeless identity class.** If `S14`'s identity home is a **commit** rather than a tracked blob
   path, it reproduces `P-MB-5` exactly: `P11` (L288) has no commit-object arm and §7.4 (L352–358) has
   none either. Recommend: `S14` is a tracked blob under `S13`'s tree so branch (a) resolves it.
4. **New predicate needed.** A predicate is required that states "`S8`/`S9` are measured from the bundle
   whose identity equals `S14`'s recorded digest, and `P9` selects its target from `S14`, **not** from
   `S3`'s output root" (2)–(3). Without it, `P9` still reads `S3`'s producer-authored root (L286) and
   `P-MB-14` survives.
5. **New failure code needed.** A seal/identity mismatch condition (e.g.
   `BUILD_OUTPUT_SNAPSHOT_MISMATCH`) has no §11.1 row, so `V-9`'s 31-code count (L698, L145) and
   `V-11`'s "zero gaps" (L700) break. §11.1's 31 rows → 32.
6. **New §12.2 prerequisite row (required).** Named row: *"Verifier-sealed build-output snapshot
   captured before measurement, with the measurement target a verifier-owned constant"* — inserted into
   L647–658, renumbering prerequisite #10 and invalidating L617/L658 references. Without it the
   architecture's own closing mechanism is a §12.2-invisible capability.
7. **New `I-10` obligations.** `S14`'s digest, its retention home, and its retention policy are new
   required fields. The retention home/policy have **no predicate consumer** today (`P11` resolves
   references; §7.4 is a rule, not a predicate), so AC-1 creates new `P-MB-17`-class violations unless
   a predicate is added. `V-10` (L699) cannot detect it.
8. **Tier classification.** A new `MACHINE`/`MACHINE (Tier-1)` label is needed; the binding arm is
   Tier-1 (§12.3 L669) while the digest-equality arm is Tier-0. Declaring the binding arm Tier-0 would be
   a fresh `P-MB-12`-class false-enforcement claim.
9. **Privacy coupling.** If `S14` retains the bundle **bytes**, the retained object embeds
   `Contents/_CodeSignature/CodeResources` (`MEASURED`, E6) and a DR expression embedding a CN with an
   email and team id (`MEASURED`, E5), while §10.4/V-12 (L569–575, L701) forbid it. The snapshot must be
   a digest manifest, or §10.4/V-12 must be rewritten in the same revision.
10. **New verification instruments.** §13 needs a new `V`-check for the snapshot identity and one for
    the `P9`-binding, plus a rule for whether `V-4`'s domain now includes snapshot cells.
11. **Producer-root trap.** Nothing in AC-1 prevents the implementation from continuing to derive the
    measurement path from `S3`'s output root (L286, L651). The architecture must state the derivation
    explicitly, or the new node is decorative.

### AC-2 — redefine `S9` in place as the identity-bearing snapshot (no new node, no new ordinal)

1. **Does not close `P-MB-14` at the class default.** `S9` is created at `N5` (L99, L163). If `S9` is
   now the identity-bearing snapshot but still written at `N5`, the identity is assigned at measurement
   time; the `N4`→`N5` swap window (L332–333) stays open and `S9`'s clause (L286) stays
   self-referential.
2. **If instead AC-2 moves `S9`'s creation to `N4`**, it re-draws §4.1/§4.2/§4.5 (L163, L240, L188) and
   `V-4`/`V-5`'s ordinal boundary — i.e. it becomes AC-3-in-substance and must pay AC-3's costs below.
   **This is a decision the class description does not settle, and it determines whether `P-MB-14` is
   eliminated.**
3. **New same-ordinal hazard.** If `S9` (the snapshot) still shares ord 5 with `S8` (the entitlement
   extraction) and either is derived from the other, the `P-MB-1`/`P-MB-2` class recurs *inside the
   snapshot pair itself* — and `V-4` (L693) will not see it, exactly as it cannot see `S2`←`S1`.
4. **Semantic collision with two consumers.** `S9` is consumed by `P9`, `P12`, `S11`, `S12` (L99) and
   named in `N6b`'s "may digest" list (L189). Re-defining `S9` changes `P9`'s referent without changing
   `P12`'s (generation-identity separation, L289) — a single artifact would carry two unrelated
   normative meanings, violating `I-4`'s one-artifact-one-role discipline (L256) in spirit and making
   `V-10`'s consumer cells ambiguous.
5. **Retention dual-channel.** Because the snapshot is also the measurement result, it is authored by
   the same actor that measures — the "shape ≠ provenance" property §9.7 (L497–502) exists to forbid.
   A separate object is *not sufficient* for trust (L499–502), but collapsing them removes even the
   shape separation.

### AC-3 — split `N4` into `N4` + `N4b` with a second content-addressed commit

1. **Breaks the package topology and the additive rule.** §7.4 (L343) requires "the exact Git topology
   `parent(S13) = S7`". A verifier seal commit created between `S7` and `S13` **interposes a commit**, so
   either `parent(S13) ≠ S7` (violating L343 and `I-3` L255) or every commit in the chain must be
   re-declared a permissible ancestor of `S13`. The additive-diff check at L344 compares `S7`..`S13`
   directly and would additionally see the seal commit's tree.
2. **Second homeless commit identity — `P-MB-5` class, made worse.** The seal commit's SHA is a
   commit-object reference. `P11`'s two arms (L288/L347–351) and §7.4's two branches (L352–358) have no
   commit-object arm, so AC-3 adds a **second** unresolvable identity of exactly `S7`'s class. This is a
   direct answer to the `P-MB-5` question: AC-3 does not give `S7`'s SHA a home; it creates a sibling
   defect.
3. **Stage count and §3.4.** `N4b` makes 10 stages (L142, L691 `V-2` expects 9). If `N4b` is presented
   as a **sub-stage** (like `N6a`–`N6c`), then §3.4's "Sub-stages | 3" (L143) becomes 4 and §4.2's
   table (L188–190) gains a row; either way a declared count changes.
4. **New failure code + `I-6` review.** A seal-mismatch code is required (§11.1 → 32), and `I-6`
   (L258, "no artifact's bytes depend on a value created at a later stage **or sub-stage**") must be
   re-checked across the new boundary — in particular whether `S8`/`S9` at `N5` depend on a value created
   at `N4b`, which is lawful (later stage) but must be declared.
5. **Retention.** The seal commit **contains** the bundle bytes only if they are committed; committing a
   ~signature-bearing `.app` into a tracked path directly engages the `P-MB-16` field class
   (`MEASURED`, E5/E6). If the seal commit contains only a digest, conjunct (C) is unmet and `R10`/`OD-9`
   (L746) remain live.
6. **Ordering interaction with `N8`.** §4.1 L181 says "`N8` is evaluated **before entry** … and
   re-asserted before `N7`". A new pre-`N5` seal step needs its own gate ordering statement, or the
   `N8` re-assertion point is under-specified.

### AC-4 — sealed-build-destination (build writes into a verifier-owned sealed destination)

1. **`§7.4` L358 explicitly disqualifies the destination.** "`.stage-b-build/`, the ephemeral scratch
   directory, and the build-products directory are **never** an acceptable home." A sealed destination
   is by construction one of those, so **the snapshot acquires a third homeless reference class** and
   `EVIDENCE_NOT_RETAINED` (L615) fires on every run unless §7.4 gains a third branch. (`MEASURED`: the
   current retained build root is exactly `/…/.stage-b-build/`, untracked and not gitignored — E2/E3.)
2. **Contradiction with the renderer's write-root rule.** §10.2 (L537) and `MEASURED` E9 fix the write
   root as `--output-root or roots.output`, and §7.2's three simultaneous preconditions (L329–331)
   require "the output root equals the value recorded in `S3`". If the sealed destination is verifier
   owned, either `S3`'s recorded root is no longer the build's output root (breaking L329–331 and
   `OUTPUT_ROOT_AMBIGUOUS`, L600) or the destination is a post-build move (restoring the swap window
   AC-4 exists to close). **AC-4 must state which.**
3. **`P9` still reads the producer root.** `P9`'s text (L286) and §12.2 #3 (L651) derive the measurement
   target from "`S3`'s recorded output root and the `N4` build". AC-4 leaves that derivation in place, so
   conjunct (A) is unmet until `P9` is rewritten to use the sealed-destination constant.
4. **Sealer identity/independence.** Who "owns" the destination is a §3.1 `Owner` column value, not an
   enforcement; §9.5 (L475–477) states commit identity does not separate the actors. AC-4 needs an
   explicit statement of the sealer's enforcement mechanism, or AC-4's "seal" is a naming convention.
5. **New failure code and `I-10` field.** A destination-declaration field and a mismatch code are both
   new; the destination field is unconsumed unless a predicate reads it (`V-10` cannot detect this,
   L699).
6. **Privacy (identical to AC-1.9).** The sealed destination holds the signed bundle, hence
   `_CodeSignature` (`MEASURED`, E6) and the DR/CN (`MEASURED`, E5) → §10.4/`V-12` (L569–575, L701).

### AC-5 — retained-manifest-only (no bytes retained; manifest is the identity home)

1. **Fails conjunct (C) categorically.** With no bytes retained, a later auditor cannot re-measure; the
   durable-home residual `R10` and owner decision `OD-9` (L746) remain open by definition, so `P-MB-14`
   becomes `REQUIRES_SEPARATE_DECISION` rather than closed.
2. **Directly contradicts the retention rule.** L358 states "`S8` and `S9` live under branch (a)" — a
   path **present in `S13`'s tree** — and L352–353 requires every digest in `S8`…`S12` to resolve to a
   retained home. A manifest-only home satisfies neither for the bundle bytes; `EVIDENCE_NOT_RETAINED`
   (L615) and `V-13`-class expectations are unsatisfiable for the bundle itself.
3. **`P9`'s `S9` clause becomes unverifiable, not merely self-referential.** "`S9`'s per-file digest set
   equals the verifier's own read of that same bundle" (L286) is checkable once at `N5` and **never**
   again, so `§9.7`'s trust claim (L500–501) is unsupportable rather than merely conditional.
4. **New `I-10` violations.** The manifest's retention-home and retention-policy fields are required and
   unconsumed, and the bundle identity has no consumer beyond the one-shot `N5` check.
5. **Manifest as the identity home invites a second homeless identity** if the manifest is a commit
   rather than a tracked blob (`P-MB-5` class).
6. **The `P-MB-15` rhyme.** AC-5 reproduces `P-MB-15`'s structure in a new place: a tracked record
   (the manifest) is made the proxy for an untracked object (the bundle bytes), exactly as §10.3's L552
   forbids a digest from standing in for the raw-discovery bytes while L553–554 permits the ledger to
   hold one. If AC-5 is chosen, §10.3 must be reconciled with it, or the spec will contain two
   contradictory "digest-of-an-unretained-object" rules.

### Cross-class defects (introduced by the architecture regardless of class)

| New defect | Classes | Why |
|---|---|---|
| `§3.4`/`V-1`/`V-2`/L146 count contradictions | AC-1, AC-3 | node/stage/ordinal-group counts change |
| `§15` L760–761 "name what it replaces" violation | AC-1, AC-3 | a node and/or code are added without a named replacement |
| `§11.1` code count → 32, `V-9` expectation broken | AC-1, AC-3, AC-4 | at least one new fail-closed condition |
| New `§12.2` row required; #10 renumbering; L617/L658 refs stale | AC-1, AC-3, AC-4 | the seal/snapshot capability does not exist (§12.3 L669) |
| `P9` must be rewritten off `S3`'s producer root or `P-MB-14` survives | **all five** | L286/L651 keep the producer-authored derivation |
| Bundle-byte retention widens the `P-MB-16` privacy surface | AC-1, AC-3, AC-4 (if bytes committed) | `MEASURED` E5/E6 binding |
| New required-but-unconsumed fields (retention home, retention policy) | AC-1, AC-2, AC-3, AC-4, AC-5 | `I-10` L262 and `V-10` L699; §7.4 is a rule, not a predicate |
| `→` overload instance count grows | all five | `P-MB-4` L200 vs L224/L237/L338 |
| `V-4`'s ordinal domain changes | AC-1, AC-3 | `P-MB-3` L693 |

---

## 11. ORDERING ADVICE

**Must be fixed in the SAME revision as the architectural change** (because the architecture changes
their line references, their form, or their satisfiability):

1. **`P-MB-14`** — the architectural change itself. It cannot be deferred: under AC-1/AC-3/AC-4 it is
   the object of the change, and `P9` (L286), §9.7 (L500–501), §7.2 (L332–333), §12.2 #3 (L651), and
   §14.2's `R10`/`OD-9` line (L746) must all be edited together or the change is internally inconsistent.
2. **`P-MB-1`** and **`P-MB-3`** — the ordinal assignment (L199, L146), the `§3.1` consumption cells, and
   `V-4` (L693) are **directly rewritten** by any new node or new ordinal. Fixing them in a later
   revision would require re-fixing the text twice.
3. **`P-MB-13`** — §12.2 (L647–658) **must** gain the named snapshot prerequisite row in the same
   revision; otherwise the architecture's closing mechanism is not a gate and `N8` still cannot fail
   closed on it.
4. **`P-MB-17`** — the new node's required fields must be given consumers in the same revision, or the
   architecture immediately creates new `I-10` violations that a later reviewer must re-open.
5. **`P-MB-12`** and **`P-MB-18`** — the new predicate's tier label and the new `V`-checks/instruments
   are part of the same edited surfaces (§6 legend L269–274; §13 L690–712; §2.2 L74). Deferring them
   leaves the spec asserting enforcement it lacks — the exact `MC-5` class.
6. **`P-MB-5`** — the resolution arms in `P11` (L288) and §7.4 (L347–358) are the same text the new
   identity must resolve through; AC-3 and AC-4 make this strictly worse. Same revision.
7. **`P-MB-16`** — if the chosen class retains the bundle bytes, the §10.4/`V-12` rewrite (L569–575,
   L701) is a **precondition of the retention design**, not a later cleanup (`MEASURED` E5/E6).

**Can safely follow in a later revision** (invariant under every AC class; no line-reference coupling to
the architecture):

1. **`P-MB-6`**, **`P-MB-7`**, **`P-MB-8`**, **`P-MB-9`** — the owner-ruling resolution model, the default
   lifecycle, the `STANDING` contradiction, and the dead/overlapping codes. All live in `P1`–`P5`/§9/
   §11.1 over the pre-`S0` domain; no build-output architecture touches them. Note `P-MB-6`/`P-MB-7`
   remain **independently architecture-threatening**: if the owner declines the dedup rule or the
   default-state rule, the one-way DAG and the B1 fallback do not function, and that failure is
   orthogonal to this lane's architecture. Sequence them immediately after, not arbitrarily later.
2. **`P-MB-10`** — declaring the permitted entitlement-key constant is a self-contained text act over
   `P16`/§9.4(4)/§11.1/§12.2 #8 (L293, L459–461, L606, L656). Must **not** be closed by deriving the set
   from the snapshot (§10/AC-1 trap 9).
3. **`P-MB-11`** — binding `baseline_value` to the constant or deleting the field (L407 vs L285/L291)
   is independent of the snapshot.
4. **`P-MB-2`** — the `S6`→`S5` ordinal repair (L199, L457) is positionally untouched by every AC
   class; if the ordinal table is being rewritten for `P-MB-1` anyway, do it in the same pass as a
   convenience, but nothing forces it. Same for **`P-MB-4`**, whose fix is a notational cleanup that
   becomes easier once the arrow chains are being re-drawn.
5. **`P-MB-15`** — the §10.3 ledger loophole (L552–554) is about raw discovery and is unaffected; it can
   follow, **except** that if AC-5 is chosen it must be reconciled in the same revision (§10/AC-5.6).

---

## 12. Unresolved blockers / `NOT_OBSERVED`

- **The chosen architecture class is not fixed by the coordinator.** Every classification above is
  therefore given against the space AC-1…AC-5, with `P-MB-14`'s classification made explicitly
  class-dependent (§7, §9). **No architecture class was selected by this lane**; selection is the
  coordinator's/owner's act.
- **`OD-9` and `R10` are undecided** (L746) and this lane takes no owner decision. Under AC-5 they are
  the reason `P-MB-14` is `REQUIRES_SEPARATE_DECISION` rather than closed.
- **`NOT_OBSERVED`:** whether a future verifier implementation can obtain an app/bundle input surface
  (§12.2 #3). This lane ran no build, sign, or `codesign` mutation and made no probe; §12.3's measured
  gap (L667–673) is accepted as the current state, and `MEASURED` E7 independently reproduces that the
  verifier CLI has no app/bundle argument today.
- **`NOT_OBSERVED`:** the signing identity's exact contents. This lane deliberately did **not**
  transcribe any common name, email address, team identifier, or personal value; E5 records only
  boolean/shape properties of the `certificate leaf[subject.CN]` expression, per `AGENTS.md` §6/§13 and
  the privacy floor of §10.4 (L572–573).
- **`NOT_OBSERVED`:** the prior-turn V-verification run records. §7's `V-1`…`V-23` are treated as text to
  be annotated, not as executed results; no `PASS` is claimed for this specification, this lane, or any
  architecture class.
- **Not fixed by this lane:** no local defect was remediated, no spec byte was edited, and no candidate
  file was changed. `docs/gates/gate0/rulings/` does not exist (`MEASURED` E1); the
  `ENTITLEMENT_ALLOWLIST_VIOLATION` implementation does not exist (`MEASURED` E8).

---

## 13. Attestation

| Item | Status |
|---|---|
| Files written | exactly one (this memo) |
| Candidate files changed | **NONE** |
| Git writes | `git add <memo>` + `git commit` on the lane branch only |
| Spec / audits / contracts / plans / `COORDINATOR_STATE.md` / C² spec / rev-9 plan / canonical `main` | **UNCHANGED** by this lane |
| Runtime code, tests, scripts, schemas | **UNCHANGED** |
| Local defects fixed | **NONE** (by instruction) |
| Build / sign / mutating `codesign` / `swift build` / live probe | **NONE** |
| Network / provider call / model download / dependency install | **NONE** |
| Protected media touched | **NONE** |
| Nested delegation | **NONE** |
| Push / branch creation | **NONE** |
| Owner decisions taken | **NONE** |
| Effective model/reasoning | `deepseek-official` / `deepseek-flash` / `high` — VERIFIED (§2) |
| Memo commit SHA | the single commit on this lane branch whose only changed path is this memo; **verify the actual SHA with `git log --oneline -1` on the lane branch** rather than trusting a value baked into the memo. A commit cannot contain its own object id, so any SHA written here is pre-amend; this memo was committed first as `c07cb8d` and then amended once to record that SHA, yielding the head SHA reported in the lane handoff. Exactly one commit exists above `base_sha` (`git rev-list --count 59b8bfa…HEAD` → `1`) and it contains this memo only |
| One-line verdict | **`LANE_F_COMPLETE`** |

**Primary output:** this memo —
`docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md`.
