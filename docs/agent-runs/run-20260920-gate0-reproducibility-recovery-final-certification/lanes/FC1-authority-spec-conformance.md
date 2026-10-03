# FC1 — Authority / specification conformance (final certification lane)

**RUN:** `run-20260920-gate0-reproducibility-recovery-final-certification`
**LANE:** `FC1-authority-spec-conformance`
**Object under certification:** Gate-0 Stage-B C² v3 reproducibility-recovery design at frozen SHA
`7be6105dd7d89627006805ae371f3178f49a95ec`.
**Role:** independent certifier. No remediation, no design edit, no implementation, no probe.

---

## 0. MANDATORY PREFLIGHT (performed first; gate PASSED)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC1-authority-spec-conformance
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC1-authority-spec-conformance
branch=cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC1-authority-spec-conformance
base_sha=7be6105dd7d89627006805ae371f3178f49a95ec
head_sha=7be6105dd7d89627006805ae371f3178f49a95ec
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC1-authority-spec-conformance.md
```

Commands and observed output:

| Check | Command | Observed |
|---|---|---|
| branch | `git branch --show-current` | `cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC1-authority-spec-conformance` |
| starting HEAD | `git rev-parse HEAD` | `7be6105dd7d89627006805ae371f3178f49a95ec` |
| HEAD == BASE_SHA | compare | **YES** |
| branch is not `main` | compare | **YES** — not `main` |
| worktree is not the canonical controller worktree | `git rev-parse --show-toplevel` | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC1-authority-spec-conformance` ≠ `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| worktree path matches assigned lane | compare | **YES** |
| tree clean at start | `git status --porcelain` | empty |

No BLOCKED condition. The canonical controller worktree was read only (read-only `ls`/`shasum`/`plistlib`
inspection of untracked local artifacts); nothing was written there.

### 0.1 Object integrity (independently re-verified, not taken from the brief)

| Item | Claimed | My measurement |
|---|---|---|
| design lines | 932 | `wc -l` = **932** |
| design git blob | `de0e1ebabad696593421105972db8c959ec7c1d5` | `git rev-parse 7be6105d:<design>` = **match** |
| design sha256 | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` | `shasum -a 256` = **match** |
| C² spec file blob | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | **match** |
| C² spec semantic blob | `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` | object exists (`git cat-file -t` → `blob`, 118 763 bytes); `diff` against HEAD file = **exactly the four post-approval metadata lines 4–7**, no semantic delta |
| v3 plan blob | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | **match** |
| `44c33c4b` is an ancestor of HEAD | — | `git merge-base --is-ancestor` → **YES**; `git log --oneline 44c33c4b..7be6105d` = **one commit** (`7be6105d`) |

### 0.2 Model / reasoning — VERIFIED EFFECTIVE, with the honest limitation

- Session record for **this** lane: `~/.dsh/storages/session_projcache/sessions/51045ce4-9e03-4150-961b-1e37051fbe19.json`
  → `"provider": "deepseek-official"`, `"model": "deepseek-flash"`, `"reasoningEffort": "high"`
  (the record also contains this lane's own task text `FC1-authority-spec-conformance`). Sibling
  FC2/FC3/FC4 session records show the same triple.
- `~/.dsh/settings.yaml:11–14` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`.
- **VERIFIED EFFECTIVE: `deepseek-flash` / `high`** — matches the parent-declared intent for this lane
  and `AGENTS.md` rule 21 (certification ⇒ `high`). `deepseek-max` is **not** used and is **not**
  present anywhere in the config surface.
- **Limitation (recorded, not glossed):** the harness `subagent` tool exposes **no** per-child
  provider/model/reasoning override, so I can verify the *session-level* effective values above but
  **cannot independently observe the per-request reasoning budget actually spent**. No per-request
  reasoning trace is persisted under `~/.dsh/` for this lane. Per-child reasoning is therefore
  `NOT_OBSERVED` as an independent measurement; the session-config value `high` is what is verified.

---

## 1. What the design is, on its own terms

`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`:

- Header `:3–4`: "candidate recovery design (DESIGN ONLY — not an implementation plan, not an
  implementation authorization, not a promotion)".
- `:34–35`: "It is **not** an implementation, an implementation plan, a spec revision, or an
  authorization. **It authorizes nothing.** Every action it describes requires the owner decision
  named in §10."
- `:610–611`: "Tier 0/1 are runtime/source work and are **out of scope** here. This document designs
  them; it does not perform them."
- `:928–930`: "This document stops at design approval. It does not create an implementation plan,
  does not authorize implementation, does not execute the live probe, and does not promote Gate 0."
- `:912` design status `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL`; the status is
  a **claim**, and `:905` says so explicitly ("stated as a **claim requiring independent approval**,
  not as an attested state").

So the **four-way distinction is kept separate** and stated:

| Layer | Where the design locates it |
|---|---|
| (i) owner **design** approval | `:14` `READY_FOR_OWNER_APPROVAL`; `:912`; stops at approval |
| (ii) **plan** authority | §1 row `:53` — plan rev 9 "owner-authorized for pre-live Tasks 1–20" |
| (iii) **implementation** authorization | `:34–35` "authorizes nothing"; §7 `:610–611`; OD-8 grants V1/V2 implementation only if the owner so decides |
| (iv) **live-probe** authorization | OD-3 "Does not authorize: the live v3 signed probe (still needs the separate Step-P authorization naming the certified candidate, app digest, …)" `:717–720` |

**Answer to "does the design explicitly state it is not implementation authority?" — YES**, at
`:3–4`, `:34–35`, `:610–611`, `:928–930`. This is not a design that claims authority it lacks.

---

## 2. The actual authority stack — what each named instrument really says

### 2.1 Owner rulings actually recorded in the repository

| # | Ruling | Recorded at | What it actually says (verbatim substance) |
|---|---|---|---|
| R-StepD | **Step D requires literal BYTE invariance** | `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:237–245` | "The owner ruled that Step D is **literal byte invariance**, not category-, key-set- or semantic-level policy invariance. The baseline `c6e5d058…` must not be replaced with the environment-current digest, and the drift is a **build-input reproducibility problem**, not permission for the policy to drift. One bounded `systematic-debugging` pass (Steps A–D) was authorized, with no live probe, no provider/model/dependency activity, and no entitlement widening." |
| R-B/D4 | **Frozen historical plan is not rewritten** | `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md:493–506` | "The owner ratified **D4** … as a **spec-correct execution deviation** and ruled the implementation behaviour authoritative … The frozen historical implementation plan is **not** rewritten. D4 stands as a disclosed and now owner-ratified supersession of the plan's Task-7/10A oracle *text*, not of the plan's normative precedence … No Phase-A source recertification is required." |
| R-C131512 | **Bounded C13/C15/C12 implementation amendment** | `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:3–28` | The missing v3 `C13`/`C15`/`C12` bodies are "an **implementation-plan decomposition omission, not a new architecture choice**" because revision 6 already freezes their semantics. "**No revision 10 was created.** Revision 9 … remains the single canonical plan. **C² architecture was not reopened.**" Only the predicate bodies + "minimum verifier-side plumbing and test/fixture changes" were authorized; "No producer envelope field was added." |
| R-B1seam | **B1 deterministic-time seam** (a *different* B1 from the design's §5.7b B1) | `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:426–441` | The owner ruled: "**do not** refresh or rewrite the frozen v1/v2 expiry constants or historical fixtures/tests, and **do not** waive the 25 failures as an accepted certification deviation. The condition is a **test-harness deterministic-time** defect, and a test-only/non-historical correction was authorised using the verifier's already-supported explicit `--now` mechanism." Discharged as an autouse `tests/gate0/conftest.py` seam. |
| R-A / R-C | Phase-A acceptance / AGENTS.md rule 21 interpretation | `run-20260913-…/ledger.md:485–491`, `:508–528` | Not load-bearing for this design; recorded for completeness. |

The design's citations of R-StepD (`:78`, `:88`) and of R-B/D4 as the M1 precedent (`:715`) are
**accurate in substance**.

### 2.2 C² specification revision 6 — what the cited sections actually require

Spec path `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
(1805 lines; file blob `f0d070f6…`).

- **§28 `:1143–1159` (Swift / re-sign architecture).** A bounded Swift change "is **not entitlement
  widening**", and the implementation "must preserve, byte-identically where applicable — the same
  signing-identity policy; the same bundle-identifier policy; the same designated-requirement form;
  **a byte-identical rendered entitlement policy, produced by the unchanged renderer, which takes no
  mode input**; no outgoing or incoming network entitlement widening." Then: "A **new executable/app
  digest is expected** and must create a **new** target-safety and repeatability binding rather than
  pretending the previous digest still governs. The previous digest's receipts and artifacts are
  preserved as historical." → §28's byte-identity clause is a **mode / unchanged-renderer invariance**
  property; the design's reading A (`:800–812`) is a fair reading, and the design's §10 "one spec-layer
  question" correctly relies on it.
- **§41 `:1520–1542` (run-evidence durability / target-safety refresh).** Requires a **tracked** exact
  run-evidence directory, the tracked effective run config, the schema versions, `execution_mode`, the
  exact target literal, the ruleset, **"the entitlement-inventory digest"**, the new signed app digest,
  `execution_source_identity`, the Stage-A candidate identity, the target-safety artifact reference and
  the run-config digest. Then: "A **v3-bound target-safety validation artifact must be regenerated
  offline** … `target_safety_state` must be **re-derived `VALIDATED` immediately before execution** …
  an expired, stale, or untracked-v2 binding must **never** be silently reused." → §41 requires the
  **digest**, not the render *input set*; this is the design's §2.4/§3 finding 7 claim, and it is
  **correct** (`:1531`).
- **§42 `:1544–1564` (tamper-evidence limitation).** Self-attested worker data is **not**
  cryptographically attested and must never be described as such; evidence references must be
  digest-bound and mismatch must fail closed; "**no new entitlement, key, or signing mechanism is added
  merely to manufacture cryptographic receipt signing.**" Closing R1 (attestation) "would therefore
  alter the very entitlement inventory C13 reads" → a **reconsideration trigger**. The design's R1
  (`:652`) states this accurately.
- **§26 `:1093–1118` (version model v1/v2/v3).** Exact string equality; "No historical receipt is
  retroactively promoted, reinterpreted, rewritten, or upgraded"; the v3 branch is added alongside the
  frozen v2 branch. → Supports *preservation and non-promotion* of Generation A. It does **not** by
  itself authorize a new run.
- **§47.2 `:1694–1705` (no retroactive reinterpretation).** "historical receipts remain **immutable**;
  historical version-local results remain **reproducible**; their **current promotion eligibility**
  under v3 is **separately false**." → Same character as §26.
- Supporting: **§7 `:229–245`** (v3 predicate table C1–C13, C14 retired, C15; C7 = "No proxy
  contamination or fallback route"), **§38 `:1423–1456`** (the v3 ordered walk), **§11.5 `:602–628`**
  (`target_safety_state` **DERIVED by the verifier**; a producer-written `VALIDATED` string is never
  security truth), **§15.4 `:787–814`** (verdict vocabulary PASS / NEEDS_WORK / INVALID_PROTOCOL /
  BLOCKED_PREREQUISITE), **§51 `:1772–1784`** (Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED`, no
  Stage-B `CERTIFIED_CANDIDATE_SHA`, no promotion, `M3_SYNTHETIC_READY`).
- The design's §1 rows for `NEEDS_WORK` (`spec §51 :1781`), no candidate SHA (`:1779`) and no promotion
  (`:1783`) are **line-exact**. §26 `:1093–1118` and §47.2 `:1694–1705` citations are **line-exact**.

### 2.3 Frozen v3 plan revision 9 — blob `f6b89017…`

- **Global Constraint 2 `:71`:** "**No entitlement or signing-policy widening**; rendered entitlement
  policy **byte-identical** (Task 3 step 7)." — **Global Constraint 5 `:74`:** "**No
  producer-authored security truth.**" Both cited correctly by the design (`:88`, `:550`).
- **Task-20 Step D `:1906–1908`:** "rebuild and re-sign from that SHA … require the rendered
  entitlement policy digest to equal the baseline `c6e5d058…` **byte-for-byte**; require
  `network.client` and `network.server` absent; require the designated-requirement form unchanged."
  The plan text **does not name the command or the artifact** whose digest is compared → OD-1 is a
  genuine ambiguity, not a manufactured one.
- **`<run_id>` parameterization (S24/S25) `:110–111`:** S24 `docs/gate0/runs/<run_id>/` "Tracked
  pre-live evidence package (Task 20 only)"; S25 `docs/gate0/macos-stage-b-c2-v3-receipt.md`. Used at
  `:1880`, `:1919`, `:1924`, `:1936`. → A new generation is expressible under the frozen plan without
  editing it. The design's citation (lane E §7 item 4) is correct.
- **Task-3 Step-7 cross-reference (design finding D-4):** Global Constraint 2 cites "(Task 3 step 7)",
  but plan `:648` Task 3 Step 7 is **"Commit"**, and `grep -i entitle` over the whole Task-3 body
  (lines 442–651) returns **no hit**. **D-4 CONFIRMED.**
- **Plan revision table `:18–28` is tracked provenance of the highest quality:**

  | Revision | Blob (plan `:~20–28`) | My check |
  |---|---|---|
  | 1 | `1dab3402b87b9eeb89daea43a04effcd42b0f7e9` | = the initial plan blob (`git rev-parse b83479d:<plan>`); **no baseline entitlement row at all** (`grep -i baseline` → only "full suite baseline") |
  | 2 | `df03980d37a77c311c3923cbd352580fb04c7198` | baseline row present **with** the `(.stage-b-build/StageBSandboxRunner.entitlements)` qualifier |
  | 3 | `67c0cbf18540675ca0efcb42cdaf64970146d791` | same, qualifier present |
  | 4 | `ea4b660b5ff2d5adbfd5937d4c856393bfe1227f` | qualifier **absent** |
  | 9 | `f6b89017…` | qualifier absent |

  So the qualifier survived revisions 2–3 (including the interim commits `6ccddcb`, `9a76dcd`) and was
  **dropped at revision 4**.

---

## 3. The specific challenges — my verified answers

### 3.1 Is OD-1(a) supported by tracked provenance?

**Partly: the fact is confirmed; the design's stated corroboration is not what the tracked text says.**

Confirmed:
1. Revision 1 = `1dab3402` (`plan :20`) has **no baseline entitlement row**. Design E-5's claim is
   **correct**.
2. Revisions 2–3 **do** qualify the baseline row with
   `(.stage-b-build/StageBSandboxRunner.entitlements)`. Design E-5's claim is **correct**.
3. The **v2 receipt** is the decisive provenance and the design cites it accurately:
   `docs/gate0/macos-stage-b-c2-v2-receipt.md:54–60` documents
   `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null`;
   `:75` records `--entitlement-inventory` = that path; `:117` records
   `entitlement_inventory_digest = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
   The v2 receipt also says (`:62–63`) that the pre-existing `codesign-entitlements.txt` "is not
   parseable and was not used" — consistent with `stage-b-build-app.sh:21`, which writes it with
   `-dvvv … 2>&1`. → `c6e5d058` is the digest of a **codesign extraction**. The chain is tracked and
   non-circular.
4. My own independent measurements (canonical worktree, read-only): the current renderer output
   `.stage-b-build/StageBSandboxRunner.entitlements` = `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`
   (matches the design's `3a2c93d0…`), 803 bytes, **plistlib** output (`http://` DOCTYPE, multi-line
   header), content = `app-sandbox: true` + **4** read-only absolute paths + 1 read-write path. This
   confirms the design's "4 read-only paths" correction and the plistlib half of the structural
   impossibility argument. `scripts/stage-b-render-entitlements.py:26` is
   `write_bytes(plistlib.dumps(render(d,root), sort_keys=True))` → the renderer **cannot** emit a
   codesign serialization.
5. Tool-invariance: `git rev-parse 9a76dcd:<renderer>` == `git rev-parse HEAD:<renderer>` ==
   `77451d264f37d0290175bedacfe7c090371760a8`; discovery ==
   `3ce8c3875ddf23539a26c67895dc96179dc3bf23` at both. Design claim **CONFIRMED**.

Not confirmed as stated:
6. Design `:178–182` (§2.4 bullet 1) says the plan-revision qualifier is "tracked evidence that the
   baseline was understood as the *extracted inventory artifact*, not as a fresh renderer output".
   The revisions it cites do **not** say that. Both revision 2 and revision 3 carry **two** rows
   (verbatim from `git cat-file -p df03980d…` / `67c0cbf1…`, plan lines 34–35):

   ```
   | Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`) | `c6e5d058…` |
   | Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`) | `c6e5d058…` (identical to the rendered policy) |
   ```

   The qualified row is labelled "Baseline **rendered** entitlement policy"; the codesign extraction
   is a **separate** row; and the plan asserts the extraction is "(identical to the rendered policy)".
   The tracked text therefore records a **conflation** of the two artifacts, not the claimed reading.
   The design also **omits** the row that would corroborate OD-1(a) far better (the explicit
   "Signed-bundle entitlement extraction sha256 = `c6e5d058…`" row). R1 raised exactly this
   (`lanes/R1-authority-conformance.md:561–570`, NC-2) and the final revision did not pick it up.
7. Design `:178` says "Plan revisions **1–3**", contradicting its own §13 E-5 (`:874`), which was
   corrected to "**revisions 2–3**" and explicitly notes that "an earlier draft … said 'revisions 1–3'
   and was itself wrong". The `:178` text was left unchanged.
8. Design `:180` says "**Revision 9 dropped that qualifier**". False: revision **4** dropped it (blob
   `ea4b660b…` lacks it; revision 3's `67c0cbf1…` has it). Not corrected anywhere.

**Net:** OD-1(a)'s *conclusion* — that `c6e5d058` is the codesign extraction and that Step D is
satisfiable under that reading — is supported by the v2 receipt chain plus my measurements. The
design's *stated* corroboration is contradicted by the revisions it cites. See **BLOCKER B-2**.

### 3.2 Is keeping `c6e5d058…` as pass condition B1 (§5.7b) consistent with the authority stack?

**Yes — B1 applies the owner's ruling; it does not relax it, and it is correctly conditioned.**

- §5.7b `:489–514` is headed "normative **under OD-1(a)**" and is written conditionally
  ("Under the recommended OD-1(a) reading … Therefore, under OD-1(a), generation B MUST carry … B1").
- B1 `:498` requires `sha256(A3) == c6e5d058…` (the codesign extraction of the *new* signed bundle).
  Under OD-1(a) this is exactly R-StepD's literal byte invariance applied to the artifact Step D names
  — **stronger** than generation-local reproducibility because it also catches baseline-relative
  read-path widening (`:501–504`).
- OD-3's note `:724–726`: "because B1 *retains* the historical baseline as a pass condition under
  OD-1(a), authorizing generation B does **not** relax Step D clause 1 — it applies it." That is
  coherent with R-StepD ("must not be replaced with the environment-current digest").
- OD-3's "does not authorize" list was correctly amended in this remediation: the former clause
  "reuse of generation A's baseline as a pass condition" was **removed** (visible in
  `git diff 44c33c4b 7be6105d`), which is required for B1 to be coherent. The remaining clause is
  "reuse of generation A's artifacts as *unmodified inputs to a build that writes them*".
- **Residual framing tension (non-blocking, §6 below, NB-4):** OD-3's operative first clause still
  states the *OD-1(b)* mechanism ("Step D clause 1 satisfied for generation B by generation-local byte
  reproducibility"), with the OD-1(a)/B1 mechanism arriving as an "Additionally, and decisively"
  addendum. A conditional restatement would be clearer.
- **Is OD-3's exclusion coherent with the design's own reading?** Yes for the target-safety layer. The
  design's `C07` is `C07_entitlement_inventory`, a **check id of the target-safety validation
  ruleset** (`docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json`
  → `C01_token_neutrality` … `C08_provenance`), whereas the v3 ordered walk's predicates are `C1–C16`
  in spec §7 `:229–245` / §38 `:1443–1456` (there `C7` = "No proxy contamination or fallback route").
  The two `C`-numberings are distinct vocabularies that happen to share digits. V1/V2 act on the
  former. The layer distinction is real, not a labelling device — I confirm R3's independent
  verification of the same (`lanes/R3-security-nonweakening.md:123`). And the design hedges correctly:
  if the owner reads "v3 predicates" broadly, OD-8 supplies the grant (`:733–734`).

### 3.3 Can Generation B legitimately be authorized through M1 without rewriting the frozen plan?

**Yes. The precedent is on point and holds.**

- M1 (`:713–715`): "an **owner ruling** superseding Step D clause 1 for generation B; the frozen plan
  stays byte-identical at `f6b89017…`. Precedent: Owner Ruling B / D4."
- R-B/D4 `run-20260913-…/ledger.md:493–506` is an owner-ratified **supersession of frozen plan text**
  ("a disclosed and now owner-ratified supersession of the plan's Task-7/10A oracle *text*") combined
  with the express rule "The frozen historical implementation plan is **not** rewritten." That is the
  exact mechanism M1 proposes.
- A second, adjacent precedent: R-C131512 (`run-20260915-…/ledger.md:3–14`) — "**No revision 10 was
  created.** Revision 9 … remains the single canonical plan", with the owner authorizing bounded work
  the plan had omitted. It shows the owner operating through rulings rather than plan rewrites; the
  frozen plan's own metadata still reads "awaiting owner approval" (`plan :28`) without that being
  treated as an authority problem (design §1 `:64–67` states the governing rule, and
  `COORDINATOR_STATE.md:43` applies it).
- **Byte-identity is trivially true under M1:** no commit touches the plan file, so the blob remains
  `f6b89017…`. I verified `git rev-parse 7be6105d:<plan>` = `f6b89017…`.
- **M2** (`:716`) is offered as the alternative (plan revision 10 preserving rev 9 in history) and is
  not claimed to be required. That is an honest presentation of the option, not an overreach.
- **Under OD-1(a) + B1, M1's supersession may not even be needed** — the design says Step D is
  *applied*, not replaced (`:724–726`). M1 is presented as the mechanism for the OD-1(b) path and as
  the narrowest way to authorize generation B in general. Conservative, not overreaching.

### 3.4 Are V1 and V2 correctly scoped? Is OD-8 correctly made a *required* decision?

**Yes to both.**

- §6 `:553–569`: V1 = verifier-executed `codesign -d --entitlements :-` on the bundle whose
  `app_digest` the receipt binds, compared against the artifact's `entitlement_inventory_digest`, failing
  `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH`; V2 =
  `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`. The design states the layer distinction is
  "load-bearing for authorization" and why.
- The claim is verified, not asserted: `scripts/verify-stage-b-sandbox.py:438–454` is a hard
  `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub (I read those exact lines);
  `derive_stage_b_v3_verdict` appears **only** in tests; the verifier CLI `:529–541` has **no**
  app/bundle argument. So V1 genuinely has **no host surface**, and the design discloses this rather
  than counting it as available (`:571–578`, `:660` R9).
- §6's **self-correction** `:586–589` narrows its own earlier claim (V1 removes the
  producer-authored-boolean path **for C07's entitlement evidence only**, not C13's
  `receipt["entitlements"]` block) — an honesty improvement, not a widening.
- **OD-8 framing correction `:753–759`** is correct and necessary: §7's Tier-1 V1 work requires a
  **production caller** for the v3 walk, and OD-8's own "does not authorize any change to the v3 walk"
  clause could be read to exclude exactly that. Making OD-8 a **required** decision (rather than
  "necessary only under a broader reading") removes an authorization gap that certification
  generation 1 had already flagged (C1 B-2 → ledger `:164`). This is the correct direction: it asks
  for **more** explicit authorization, never less.
- **Does any Tier-1 work require a spec revision? No.** §11.5 `:602–628` already makes
  `target_safety_state` verifier-DERIVED; §7.1 item 2 `:266` already requires the verifier-derived
  "complete signed entitlement inventory relevant to network authorization"; §15.4's verdict
  vocabulary is unchanged by adding *failure codes*; the §5.6 allowlist is strictly **stronger** than
  the frozen denylists. The design's claim that Tier 1 needs only the OD-8 owner ruling
  (`:598`) — and that a C² revision is needed **only** under OD-1(b) + a cross-environment reading of
  §28 (`:810–812`) — is sound.

### 3.5 Is the historical Generation-A failure honestly characterised?

**Yes.** The design's §2.2 table (`:83–96`) matches the tracked ledger:
`GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` at
`run-20260915-…/ledger.md:308–326`; the four non-matching reconstruction renders V1–V4 at `:292–298`
with the baseline at `:297`; "The baseline was **not** replaced" `:325`; "The Step-M package remains
uncreated" `:326`; the staged artifacts uncommitted `:333–336`; the owner authorization boundary
`Tasks 1–20`, live probe **NOT** authorized `:339–341`. Untracked-state claims are also correct:
`git ls-files docs/gate0/runs` → empty; `.stage-b-build` is **not** in `.gitignore` and
`git check-ignore` says it is not ignored.

The one substantive reframing — that the ledger's *reading* of `c6e5d058` was a category error — is
supported by the v2 receipt and by the structural argument, and the design explicitly **refuses** to
convert it into a pass: `:189–194` ("This design does not silently convert that finding into 'Step D
passes.' … That is an **owner adjudication** (§10, OD-1)"). The design deliberately does **not** delete
or weaken the token; §15 `:922` keeps `BLOCKED` "as the ledger scoped it". This is honest
reconciliation, not laundering. (Wording nuance: calling the *token's scope* "mis-stated" is loose —
the token itself is accurate about the render input; what was mis-stated is the ledger's
interpretation of which artifact the baseline digest came from. Non-blocking, NB-7.)

### 3.6 OD-1…OD-9: present, typed, non-bundled, consistent?

| OD | Subject | Type | Recommendation | "Does not authorize" clause | Assessment |
|---|---|---|---|---|---|
| 1 `:668–681` | which artifact Step D names | A/B | (a) codesign extraction | yes (`:681`) | present, correctly flagged **security-relevant**; genuine ambiguity (`plan :1908` names no artifact) |
| 2 `:683–693` | seal Generation A terminally, no retro-edit | Yes/No | YES | yes (`:690–693`) | present and non-bundled |
| 3 `:695–734` | authorize Generation B + fix Step D for it | Yes/No + mechanism M1/M2 | YES / M1 | yes (`:717–726`) | present; **conditional on OD-1** (see NB-4) |
| 4 `:777–783` | which byte object §41's digest binds (D-2/D-5) | A/B | codesign extraction + raw-file `sha256` | (none — labelled "clarifying") | present; **recommendation presupposes OD-1(a)** (NB-5) |
| 5 `:785–788` | local machine identifier in provenance | Yes/No | — | (none — "refinement") | present |
| 6 `:790–793` | Tier 0 vs Tier 1 | A/B | Tier 0 first | (none — "refinement") | present |
| 7 `:795–798` | live generation: frozen bytes vs fresh capture | A/B | re-use frozen bytes | (none — "refinement") | present |
| 8 `:736–759` | authorize V1/V2 scope | Yes/No | YES, **required** | yes (`:748–749`) | present; framing correction makes it required — correct |
| 9 `:761–775` | retain the signed bundle as tracked evidence | Yes/No | YES (minimal) | yes (`:774–775`) | present; required because of §5.1 |

- **Missing decisions?** I found none that the design's own scope requires. Residual risks that would
  need owner action *later* (R1 attestation §42 trigger, R3 off-host replay, R4 unversioned roots, R6
  un-ignore) are correctly parked in §9/§11 rather than smuggled into the decision set. The design's
  "one spec-layer question" `:800–812` is stated as conditional on OD-1(b), which is correct.
- **Contradictions?** None that grant authority. The relationships are: OD-1 selects the reading →
  OD-4's recommendation follows it → OD-3's mechanism (B1 vs V2) follows from OD-1 → OD-8 grants the
  V1/V2 implementation layer → OD-9 gives V1's measured artifact a durable home. The chain is
  directional and consistent, with OD-4 presupposing OD-1(a) (NB-5) and OD-3's first clause written in
  the OD-1(b) form (NB-4).
- **Untyped/unassigned finding:** D-4 (the dangling "(Task 3 step 7)" cross-reference) is recorded
  `:215–218` and accepted, but is assigned to **no tier and no OD**, and is never dispositioned
  (NB-6). The underlying requirement still stands in Global Constraint 2, so this does not change
  authority.

---

## 4. Generation-B legality and the two-generation model

The design's §4 (`:296–307`) rescinds the unsupported C² §16 / §27.4 citations and rests the model on
`CANONICAL_CONTRACTS.md` §1/§6 + implementation-spec §2/§6 + C² §26 + §47.2 + plan S24. I verified:

- `docs/architecture/CANONICAL_CONTRACTS.md:30` → "Retries are new attempts."
- `docs/implementation-spec-v1.1.md:46` → "never mutates an earlier run"; `:212` → "Failed attempts are
  sealed, new attempt IDs use `retry_of`".
- §26 and §47.2 as quoted in §2.2 above.

The withdrawal note at `:303–307` is a genuine self-correction (the two citations are indeed
inapposite: §16 governs repeatability *within* a run, §27.4 mode-consistent lifecycle behaviour). The
two-generation shape is legal under the tracked identity model and requires no plan or spec change.

---

## 5. VERDICT

# `NOT_CERTIFIED`

The design's *substantive* authority claims are sound — OD-1(a)'s underlying provenance, B1's
application (not relaxation) of the owner's Step-D ruling, M1's precedent, the V1/V2 layer boundary,
the "no spec revision required at Tier 1" conclusion, and the explicit separation of design approval /
plan authority / implementation authorization / live-probe authorization. **The blockers are
provenance-accounting defects, not design-substance defects.** Each is stated with its evidence and
why it is material.

### BLOCKER B-1 — The revision declares a durability property it does not have, and closes a gating blocker that is not closed

**Statement.** The commit under certification asserts that the remediated design revision's **sha256
is durably recorded**, and the run's remediation record declares the generation-2 blocker
`R1-BLOCKER-1` **FIXED**. Neither holds.

**Evidence.**
1. `docs/gates/gate0/COORDINATOR_STATE.md:58` (part of `7be6105d`): "the **sha256 of the remediated
   design revision is recorded in** `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`,
   which also records every lane/certifier base and head SHA."
2. It is recorded nowhere. `grep -rn "6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0" docs/`
   → **0 matches**; `grep -rn "6878197d" docs/` → **0 matches**; `grep -n "7be6105d\|6878197d\|de0e1eba"
   <run>/ledger.md` → **NONE**; the ledger's only `sha256` string is in the unrelated `R3-B2` row at
   `ledger.md:202`. The ledger's only freeze anchors are `ledger.md:146` (`958fc4f6`, gen 1) and
   `ledger.md:178` (`44c33c4b`, gen 2); it never names the final revision. The second half of the
   sentence **is** true (lane/certifier base+head SHAs at `ledger.md:52–57`, `:151–153`, `:183–185`),
   which makes the first half a distinct, unambiguously false claim (the "also" separates them).
3. The same commit's own `ledger.md:203` declares: "**R1-BLOCKER-1** … **CONFIRMED** … **FIXED** —
   `COORDINATOR_STATE.md` no longer freezes a moving SHA and points at the ledger for lane/certifier
   SHAs; the ledger records every base/head SHA."
4. The **design-side** half of the same blocker is also unfixed: design `:49` still reads
   "Controller head now (post-integration) | **see §14**; the design snapshot anchor is `958fc4f6…`",
   and §14 (lines 885–907) contains **no 40-hex SHA at all** (`grep -oE '[0-9a-f]{40}'` over the design
   returns only `2869bae5…`, `425d4b10…`, `958fc4f6…`, `9a76dcd…`, `c0b665d7…`, `c6e5d058…`,
   `e551bec3…`, `f0d070f6…`, `f6b89017…` — never `44c33c4b…` or `7be6105d…`). Yet design `:904`
   claims the "current-head … item" was annotated. R1's minimal fix
   (`lanes/R1-authority-conformance.md:549–551`) was not applied to the design.
5. This is the **identical defect class** that gated certification generation 2:
   `lanes/R1-authority-conformance.md:516–547` (BLOCKER-1: "authority/provenance accounting + new
   false claim on the reconciled global state surface"), where the Impact statement itself says "No
   design substance, security predicate, or non-promotion claim is affected" — and it was still a
   blocker and produced `NOT_CERTIFIED`.

**Why material.** The design's entire authority argument is SHA-anchored (§1, §5.1), and its own §5.1
normative rule forbids citing a digest whose home does not retain it. The certified revision is not
locatable from the surfaces it points to, and the run's durable record affirmatively declares a
previous-wave blocker closed when repository evidence shows it is not. A final certification lane
cannot certify a revision whose own "FIXED" closure is falsified by `grep`, nor one that repeats the
precise blocker class the prior wave gated on. Minimal fix: either record the digest (and the revision
SHA) where claimed, or delete the clause; and state the post-integration head / frozen revision in
design §1 instead of deferring to a §14 that has none.

### BLOCKER B-2 — The design's stated tracked corroboration for OD-1(a) is contradicted by the revisions it cites, and contradicts §13 E-5 in the same document

**Statement.** OD-1 is the one **security-relevant** owner decision (design `:580–584`). The design
supports its recommended branch (a) with a "tracked corroboration" claim that the cited tracked text
does not support, while omitting the row that does.

**Evidence.**
1. Design `:178–182`: "Plan revisions **1–3** explicitly qualified the baseline row with
   `(.stage-b-build/StageBSandboxRunner.entitlements)` — naming the **file path** the codesign
   extraction wrote to. **Revision 9 dropped that qualifier** … This is tracked evidence that the
   baseline was understood as the *extracted inventory artifact*, **not as a fresh renderer output**."
2. The cited revisions say the opposite about the row's identity. `git cat-file -p
   df03980d37a77c311c3923cbd352580fb04c7198` (revision 2) and `…67c0cbf18540675ca0efcb42cdaf64970146d791`
   (revision 3), plan lines 34–35, contain **two** rows:
   `| Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`) | c6e5d058… |`
   and `| Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`) | c6e5d058… (identical to the rendered policy) |`.
   The qualified row is labelled "**rendered** entitlement policy"; the codesign extraction is a
   separate row; and the plan asserts they are "(identical …)". The tracked text records a
   **conflation**, not the design's claimed reading. (The design's own D-1, `:198–202`, says the two
   artifacts share that path — which is why the qualifier cannot bear the inference placed on it.)
3. Revision 1 = `1dab3402…` (plan `:20`) indeed has **no** baseline row, so "revisions 1–3" is false;
   the design's own §13 E-5 `:874` already corrects this to "revisions 2–3" and says explicitly that
   "an earlier draft … said 'revisions 1–3' and was itself wrong" — but `:178` was left unchanged, so
   the document contradicts itself.
4. "Revision 9 dropped that qualifier" is false: revision **4** (blob `ea4b660b…`, plan `:23`) is the
   first revision without it; revision 3 (`67c0cbf1…`) still has it. No correction of this appears
   anywhere in the design, `parent-verification.md` or the ledger.
5. The corroboration the design *should* cite is present and was identified by certification
   generation 2 (`lanes/R1-authority-conformance.md:567–570`, NC-2): the revision-2/3
   "Signed-bundle entitlement extraction … = `c6e5d058…`" row.

**Why material.** The design's stated evidentiary discipline is that every claim cites its source and
nothing is asserted beyond it. The misstated claim sits in the paragraph whose whole purpose is to
corroborate OD-1, the decision the design itself labels security-relevant; the owner is being asked to
make that decision partly on evidence that does not say what the design says it says. **The conclusion
is independently supported** — the v2 receipt chain (§3.1 items 3–4 above) establishes that
`c6e5d058` is the codesign extraction, and my own measurements confirm the renderer cannot produce it
— so the required fix is a **correction and restatement** of §2.4 bullet 1 (accurate revision range,
accurate characterization, and the revision-2/3 extraction row cited), not a redesign or a change to
OD-1(a).

---

## 6. NON-BLOCKING COMMENTS (exact, each with evidence)

- **NB-1 — §5.2's blanket completeness claim is contradicted by §8.**
  Design `:340–341`: "**Every failure code in the §8 table is bound to a step above, and every step
  above has at least one code.** This correspondence is a checklist item for any future certifier."
  §8 `:643` and `:644` say the V1 and V2 codes are "**declared but not step-bound**". The substance is
  disclosed (the design itself limits those two rows); only the blanket sentence is false. R3 raised
  this as N-1 at generation 2; it persists. Fix: qualify `:340–341`.
- **NB-2 — §1's basis citation for the plan is inapposite.** `:53` gives "plan `:11`" as basis for
  "owner-authorized for pre-live Tasks 1–20"; plan `:11` is the **Spec** line ("revision 6,
  FINAL-OWNER-APPROVED …"). The authorization is correctly cited at "v3 ledger `:339–341`" (verified:
  "Owner authorization: pre-live implementation scope of the revision-9 … plan, Tasks 1–20"). R1 NC-1;
  unfixed.
- **NB-3 — §2.2 row 2 cites spec §28 for a proposition §28 does not state.** `:88` lists "spec §28
  `:1147–1154`" as evidence that "Step D required literal BYTE invariance". §28 does not name
  `c6e5d058` and its byte-identity clause is the mode/re-sign invariance the design's own §10 reading A
  describes. The proposition is supported by R-StepD and plan `:1908`; the §28 citation is loose.
  R1 NC-4; unfixed.
- **NB-4 — OD-3's operative clause is written in the OD-1(b) form.** `:699–707` asks the owner to
  authorize generation B "with Step D clause 1 satisfied **for generation B** by generation-local byte
  reproducibility", and the OD-1(a)/B1 mechanism follows as "Additionally, and decisively"
  (`:708–712`) with a clarifying note (`:724–726`). The substance is correct and the branches are
  distinguished by OD-1, but the decision text would be unambiguous if it were explicitly conditional
  ("under OD-1(a): B1 …; under OD-1(b): V2 + A16 delta …").
- **NB-5 — OD-4's recommendation presupposes OD-1(a).** `:779–781` recommends "the codesign extraction
  of the signed bundle (consistent with OD-1(a))" and "the **raw-file** `sha256` as the governing
  `run_config_digest` algorithm". Correct on the recommended branch, but the OD is presented as a
  standalone A/B; an explicit "if OD-1(b), then …" would remove the dependency. (D-5's dual-algorithm
  seam is otherwise honestly disclosed as non-blocking at §3 row 12.)
- **NB-6 — D-4 is recorded but never dispositioned.** `:215–218` accepts D-4 (Global Constraint 2's
  dangling "(Task 3 step 7)" cross-reference; verified: plan `:648` = "Commit", no `entitle` hit in
  the Task-3 body). D-4 is assigned to **no** tier and **no** OD, so nothing records that it is left
  unrepaired under M1. Non-material (the requirement still stands in Global Constraint 2), but a
  disposition would complete the FINDING→DISPOSITION discipline used everywhere else in §3.
- **NB-7 — "mis-stated scope" phrasing.** `:168–174` says "the *scope* of
  `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` is **mis-stated**". The token itself is
  accurate as to the render input (which the design affirms); what the ledger mis-stated is *which
  artifact* the baseline digest came from. The design's surrounding sentences
  (`:189–194`, `:922`) keep the token and refuse to convert the finding into a pass, so the substance
  is honest.
- **NB-8 — residual security disclosures carried over from generation 2 (cross-lane; FC3's remit).**
  §9 R9/R10/R11 disclose that V1 has no host surface, that the measured bundle has no durable home,
  and that C13's producer-authored `receipt["entitlements"]` block is outside V1's scope. R3's
  check-10 observations that (i) A14 `MANIFEST.sha256` is authored by the same producer that authors
  A2 and (ii) A11 records the §5.4 non-vacuity controls by producer self-attestation remain
  **undisclosed in §6/§9** (`lanes/R3-security-nonweakening.md:111`). I record them as an observation;
  they are outside this lane's authority/spec question and I make no finding on them.
- **NB-9 — the run's own remediation-budget bookkeeping is accurate and honest.** `ledger.md:211–227`
  states plainly that the final revision is **NOT independently certified**, that two fixes materially
  changed normative content, and that an independent certification pass is outstanding. That is
  consistent with this lane's charter.

---

## 7. `NOT_OBSERVED` register (things I could not establish)

- The `codesign -d --entitlements :-` **serialization** itself (`https://` single-line header). I
  verified the plistlib half (multi-line, `http://`) and the renderer's use of `plistlib`, but I did
  **not** invoke `codesign` on the Stage-B bundle — the brief's hard prohibitions led me to treat the
  signed-app entitlement extraction as out of bounds for a REVIEW_ONLY certifier. The `codesign`
  half of the structural-impossibility argument is therefore accepted from the design and from three
  independent prior certifiers (`ledger.md:155–156`, `:187–190`), not re-measured by me.
- The baseline plist **bytes** (only the digest is recorded) — so I could not verify
  `parsed(codesign extraction) == parsed(renderer output)` directly; I verified the renderer side's
  parsed content (4 read-only + 1 read-write + `app-sandbox: true`), which matches the v2 receipt's
  bundle description at `:49–52`.
- Per-request reasoning budget actually spent by this lane (§0.2 limitation).
- Whether the generation-A `host-discovery.json` or its invocation exists anywhere outside the two
  searched repository roots (I searched this worktree and the canonical worktree only).
- Anything about the sibling lanes of **this** run (`FC2`/`FC3`/`FC4`); their memos did not exist when
  I worked, and I read none of them.
- Whether the owner will choose OD-1(a) or OD-1(b): **not decidable by me** — it is the owner's
  decision, and the design correctly defers it.

---

## 8. Evidence index (commands actually run, read-only)

```
git rev-parse HEAD / --show-toplevel / branch --show-current            # preflight
git rev-parse 7be6105d:docs/audits/2026-09-19-…-recovery-design.md      # de0e1eba…
shasum -a 256 <design>                                                   # 6878197d…
git cat-file -t|-s 2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7              # blob 118763
diff <(git cat-file -p 2869bae5…) <spec file>                            # exactly metadata lines 4–7
git rev-parse 7be6105d:<spec> 7be6105d:<plan>                            # f0d070f6…, f6b89017…
git log --format=… -- <plan>                                             # 11 commits, rev 1..9
git rev-parse <commit>:<plan> ; git cat-file -p <blob> | sed -n …        # rev table + two-row conflation
git rev-parse 9a76dcd:<renderer> HEAD:<renderer>                         # 77451d26… (identical)
git rev-parse 9a76dcd:<discovery> HEAD:<discovery>                       # 3ce8c387… (identical)
sed -n '1,25p' scripts/stage-b-build-app.sh                              # :2 :7 :8 :11 :12 :19 :21
shasum -a 256 <canonical>/.stage-b-build/StageBSandboxRunner.entitlements  # 3a2c93d0…
python3 -c "plistlib.load(…)"                                            # 4 read-only, 1 read-write, app-sandbox True
python3 -c "plistlib.dumps({'com.apple.security.app-sandbox':True})"     # http://, multi-line
sed -n '430,460p;525,545p' scripts/verify-stage-b-sandbox.py             # :438–454 stub; CLI :529–541
grep -rn "derive_stage_b_v3_verdict" --include=*.py .                    # tests only
git ls-files docs/gate0/runs ; git check-ignore -v .stage-b-build        # untracked / not ignored
git diff 44c33c4b 7be6105d                                               # single-commit remediation delta
grep -rn "6878197d" docs/ ; grep -n "7be6105d" <run>/ledger.md           # 0 / NONE  (BLOCKER B-1)
sed -n '40,62p' docs/gates/gate0/COORDINATOR_STATE.md                   # :44 :58 :59
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<wt>/src <venv>/bin/python -m pytest \
  tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py \
  tests/gate0/unit/test_macos_stage_b_v3_verdict.py -q -p no:cacheprovider   # 55 passed
grep -o '"model"[^,]*' ~/.dsh/storages/session_projcache/sessions/51045ce4-…json  # deepseek-flash/high
```

Worktree left clean; this memo is the only file written.
