# Lane C1 — Authority / Specification / Plan Conformance Certification

| Field | Value |
|---|---|
| `run_id` | `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery` |
| `lane_id` | `C1-authority-conformance` |
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Lane worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert/C1-authority-conformance` |
| Branch | `cert/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C1-authority-conformance` |
| `base_sha` | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` |
| Write mode | `REVIEW_ONLY` (this single lane memo) |
| Declared model / reasoning | `deepseek-flash` / `high` |
| Lane question | Is the frozen recovery design authority-conformant (authority inventory, requirement provenance, OD framing, owner-decision minimality, spec/plan-change claims, two-generation legality, state reconciliation, vocabulary, non-promotion)? |
| **Verdict** | **`NOT_CERTIFIED`** (2 blockers: B-1 absent lane memos; B-2 unauthorized required strengthenings) |

---

## 1. Mandatory preflight (observed verbatim)

```
$ git -C /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert/C1-authority-conformance rev-parse HEAD
958fc4f6396a48d7d588aab869f20bc5d4ef4ae6

$ git -C .../C1-authority-conformance branch --show-current
cert/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C1-authority-conformance

$ git -C .../C1-authority-conformance status --porcelain
(empty)
```

| Preflight item | Required | Observed | Result |
|---|---|---|---|
| HEAD | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | **MATCH** |
| Branch | `cert/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C1-authority-conformance` | identical | **MATCH** |
| Working tree | clean | empty porcelain | **MATCH** |

Repository root at the same SHA: `958fc4f6…` (branch `controller/gate0/portfolio-v1`), pre-existing untracked
`.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` — preserved, never touched.
Preflight passed; no mismatch; nothing was written before this check.

## 2. Observed effective model / reasoning

| Surface | Observed |
|---|---|
| `~/.dsh/settings.yaml` → `agent-default-model` | `provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high` |
| Active session record `~/.dsh/storages/session_projcache/sessions/0a248e1c-….json` | `lastUsed.provider=deepseek-official`, `lastUsed.model=deepseek-flash`, `lastUsed.reasoningEffort=high`; `subagentModelSelectionPolicy = null` |
| Process env | only `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME` — no model/effort variable |
| Child-scoped override for **this** lane | none exposed |

**Disposition:** effective model `deepseek-flash` is **OBSERVED** and matches `declared_model`; reasoning effort is
**OBSERVED at session scope** as `high` and matches `declared_reasoning=high`. There is no child-scoped runtime
surface, so a strictly lane-local verification is
`effective_model_verification=NOT_OBSERVED_VIA_RUNTIME_SURFACE` — but no contradiction with the declared tuple,
and the only observable value is the declared one.

## 3. Files inspected

Frozen SHA `958fc4f6` (read via `git show` / `git cat-file` / `git rev-parse`, plus direct reads of the checked-out tree):

- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (blob `2755df75…`, 580 lines) — subject
- `docs/gates/gate0/COORDINATOR_STATE.md` (blob `66da30ed…`, 59 lines) and its `425d4b10` version (blob `ebc24ade…`, 43 lines)
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md` (blob `75a94ea5…`, 160 lines)
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/parent-verification.md` (blob `8313c063…`, 229 lines)
- `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` (blob `f0d070f6…`, 1805 lines; semantic blob `2869bae5…`)
- `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` (blob `f6b89017…`, 2311 lines)
- `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` (blob `45dd8ce3…`)
- `docs/architecture/CANONICAL_CONTRACTS.md` (blob `c0b665d7…`, 168 lines)
- `docs/implementation-spec-v1.1.md` (blob `b7e886b4…`)
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
- `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md` (blob `21856e9f…`)
- `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md` (Owner Ruling B / D4)
- `docs/gate0/macos-stage-b-c2-v2-receipt.md`
- `scripts/stage-b-render-entitlements.py`, `scripts/stage-b-discover-host.py`, `scripts/stage-b-build-app.sh`, `scripts/target-safety-validate.py`, `macos/stage_b/Package.swift`
- Discovery lane memos read from their **side-branch worktrees** (not reachable from the frozen SHA — see B-1):
  A `82947c9`, B `5a2b371`, C `c1d1b5e`, D `5670f2a`, E `8233be0`, F `1dbdd04`

No other certifier's memo or work was read. No live Stage-B probe, DNS/hostname/provider attempt, network call,
model download, dependency install, entitlement/signing change, MPS/CUDA, protected/archive media access, or
destructive Git operation was performed. The only executed commands beyond Git inspection were (i) the
`codesign -d --entitlements :-` extraction read (read-only, local) and (ii) an in-memory `plistlib` parse — both
deterministic measurements this lane requires, performed on the already-present untracked bundle with no writes.

## 4. Check-by-check verdict table

| # | Check | Verdict |
|---|---|---|
| 1 | Authority inventory fidelity (§1 vs frozen SHA) | **`PARTIALLY_CONFORMANT`** |
| 2 | Requirement provenance (literal only in plan, not spec) | **`CONFORMANT`** (with comments) |
| 3 | OD-1 framing honesty / completeness | **`CONFORMANT`** (with comments) |
| 4 | Owner-decision minimality & non-bundling (OD-1…OD-7) | **`PARTIALLY_CONFORMANT`** |
| 5 | Spec-change claim (none under OD-1(a); narrow §28 revision under (b)) | **`CONFORMANT`** (with comments) |
| 6 | Plan-change claim (M1 precedent: frozen plan not rewritten) | **`CONFORMANT`** |
| 7 | Two-generation legality citations | **`PARTIALLY_CONFORMANT`** |
| 8 | Stale-state reconciliation conformance (a/b/c/d) | **`PARTIALLY_CONFORMANT`** — (b) and (c) `CONFORMANT`; (a) partial; (d) scope concern disclosed |
| 9 | Formal-state vocabulary adherence | **`PARTIALLY_CONFORMANT`** |
| 10 | Non-promotion guarantee | **`CONFORMANT`** |

---

### Check 1 — Authority inventory fidelity: `PARTIALLY_CONFORMANT`

Independently re-derived every §1 row against the frozen tree:

| §1 row | Design value | Independently observed | Result |
|---|---|---|---|
| Controller head | `425d4b10…`, "equals `origin/controller/gate0/portfolio-v1`" | local `controller/gate0/portfolio-v1` = **`958fc4f6…`**; `origin/controller/gate0/portfolio-v1` = `425d4b10…` | **MISMATCH at the frozen SHA** |
| Canonical `main` | `e551bec3…` | `main` = `origin/main` = `e551bec3…` | MATCH |
| Governing C² spec | rev 6, semantic `2869bae5…`, file `f0d070f6…` | `git rev-parse 958fc4f6:docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` = `f0d070f6…`; semantic blob = HEAD file minus the 4 metadata lines (`Status`/`Final-approved semantic blob`/`Post-approval metadata blob`/`Implementation-planning status`); plan `:11` names both blobs; revision history row 6 present | MATCH |
| v3 plan | rev 9, `f6b89017…`, owner-authorized Tasks 1–20 | blob = `f6b89017…`; title "Revision 9"; v3 ledger `:339–341` = "**Owner authorization:** pre-live implementation scope of the revision-9 … Tasks 1–20. Live v3 signed Stage-B probe is **NOT** authorized."; `:346–347` names the same blob | MATCH |
| Shared contracts | `c0b665d7…`, `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` | blob identical on frozen/`main`/`origin/main`; spec `:1568` | MATCH |
| Gate-0 maturity | `M3_SYNTHETIC_READY` | `COORDINATOR_STATE` frozen `:22` (base `:13`) | MATCH (line drift only) |
| Stage-B disposition | `NEEDS_WORK` | spec `:1781`; v3 ledger `:945` | MATCH |
| `C12` | `NOT_OBSERVED` | spec `:1781`; v3 ledger `:944` | MATCH |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | does not exist | spec `:1779` | MATCH |
| Gate promotion | none | spec `:1783` | MATCH |
| `LIVE_V3_PROBE` | `NOT_EXECUTED` | v3 ledger `:944`; `git ls-files docs/gate0/runs` = 0; `git log --all -- docs/gate0/macos-stage-b-c2-v3-receipt.md` = empty | MATCH |
| Controller test surface | `1028 passed …`; slice `55 passed` | `1028 passed, 2 deselected, 0 failed` is corroborated by v3 ledger `:59`, `:83`; **`55 passed` appears nowhere in any tracked artifact** — it is a fresh coordinator measurement | `1028` MATCH; `55` **peer-uncorroborated** |
| Workspace verifier | three historical FAIL lines + secret-scan PASS | consistent with plan `:44`; **not re-run by this lane** | `NOT_OBSERVED` |

**Finding 1.1 (mismatch).** §1 is anchored to the *discovery-wave base* `425d4b10` (design header `:6`), not to
the run's frozen post-synthesis SHA `958fc4f6` (ledger `:146`). At the frozen SHA the local controller head is
`958fc4f6` and only the remote is `425d4b10`; the row's "Controller head" value is therefore stale, and the design
never names `958fc4f6` anywhere. The table carries no "state snapshot anchor" field, so a reader cannot tell which
SHA the "Verified current state (formal)" describes. Class: documentation/snapshot precision, not fabrication —
the base-anchored values were true at `425d4b10`.

**Finding 1.2.** The design's §0 evidence-discipline sentence ("Every claim below cites its source: a lane memo
(`lanes/<lane-id>.md`) …") is not satisfiable at the frozen SHA — see **B-1**.

**Finding 1.3 (independently corroborated).** Two §1-adjacent factual claims were re-measured by this lane and hold:
the v2 provenance chain (`macos-stage-b-c2-v2-receipt.md:54–59` codesign extraction command, `:75`
`--entitlement-inventory` path, `:117` `entitlement_inventory_digest = c6e5d058…`) is exactly as cited; and the
baseline literal is first tracked at `237face` as claimed.

---

### Check 2 — Requirement provenance: `CONFORMANT` (with comments)

**Exhaustive spec search** (`docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`, 1805 lines):

- `c6e5d058` — **0 occurrences**.
- `byte-identical` — exactly 2 substantive occurrences: `:1147` (generic "preserve, byte-identically where
  applicable") and `:1153` ("a **byte-identical rendered entitlement policy**, produced by the unchanged renderer,
  which takes no mode input"), plus the revision-history summary at `:32`.
- `byte-exact` — 0. `cross-environment` / `environment-invar` / `host-independent` — 0.
- `reproduc` — only `:1701` ("historical version-local results remain **reproducible**"), `:1610`/`:1648`
  (v2 evaluator reproduces its historical local verdict), i.e. *within-version* replay, never cross-environment.

**Exhaustive plan search** (blob `f6b89017…`): the literal occurs at `:40` ("Baseline rendered entitlement policy
sha256"), `:1653` (`BASELINE_ENTITLEMENT_SHA = "c6e5d058…"`), `:1908` (Step D "**byte-for-byte**"), and `:1995`
(traceability row "§28 Swift/re-sign; entitlement invariant | 3, 20 | byte-equality + identity guards | baseline
`c6e5d058…`"). `:71` carries "byte-identical" without the literal.

⇒ **The design's core claim is verified:** the *digest literal* and the *cross-environment byte-equality
requirement* exist only in the plan layer, not in the C² specification. **Comment 2.1:** the citation set is
incomplete — `:1653` and `:1995` also carry the literal, and `:1995` is the plan's own traceability row that binds
byte-equality to §28, i.e. it documents that the **plan** derived the cross-environment reading from §28.

**Design's characterisation of each cited section — all verified accurate:**

| Section | Verified content | Design characterisation |
|---|---|---|
| §28 `:1143–1159` | `:1153` byte-identical rendered entitlement policy; `:1157–1159` "A **new executable/app digest is expected** and must create a **new** target-safety and repeatability binding … The previous digest's receipts and artifacts are preserved as historical." | accurate |
| §41 `:1520–1542` | `:1531` "the entitlement-inventory digest" listed as run-evidence; `:1538–1542` offline regeneration + `target_safety_state` re-derived `VALIDATED`; **no** render-*input* retention duty and **no** equality-with-historical duty | accurate |
| §42 `:1544–1564` | self-attested worker data not cryptographically attested; accepted limitation; "altering the inventory C13 reads" is a reconsideration trigger (`:1561–1564`) | accurate (R1) |
| §43 `:1566–1577` | `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`; contract blob identical on controller and main | accurate |
| §26 `:1093–1117` | version model; `:1106–1109` "No historical receipt is retroactively promoted, reinterpreted, rewritten, or upgraded" | **not cited by the design at all** |
| §47.2 `:1694–1705` | "historical receipts remain **immutable** … their **current promotion eligibility** under v3 is **separately false**" | **not cited by the design at all** |
| §51 `:1772–1784` | no v3 candidate, no historical fixture PASS, no `CERTIFIED_CANDIDATE_SHA`, `NEEDS_WORK` + `C12 = NOT_OBSERVED`, no promotion | accurate |

**Comment 2.2:** the design cites `§16/§27.4` for the two-generation model (design `:269`) but omits §26 and §47.2,
which are the direct and much stronger authority for exactly that proposition (see Check 7).

**Answer to "does the spec impose a cross-environment byte-reproduction requirement anywhere?": No.** The spec's
repeatability section explicitly refuses byte comparison of derived fields — §16 `:823–826`: "DERIVED fields are
recomputed per run **rather than compared byte-for-byte**"; §16 `:827–832` lists what must be identical *between
identical signed-app repetitions* (intra-run). §41 `:1520–1542` imposes durability, offline regeneration and
re-derivation — not reproduction of a historical digest. **One caveat the design already discloses:** §28 `:1153`
does contain the words "byte-identical rendered entitlement policy"; whether that is cross-environment or
mode/unchanged-renderer invariance is an interpretation (design reading A).

---

### Check 3 — The OD-1 framing: `CONFORMANT` (honest and complete) (with comments)

Step D wording is exactly as cited (plan `:1908`): "require the rendered entitlement policy digest to equal the
baseline `c6e5d058…` **byte-for-byte**"; plan `:40` labels the value "Baseline **rendered** entitlement policy
sha256".

**This lane independently reproduced the design's decisive measurement (no writes, read-only local):**

```
/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app | shasum -a 256
  → c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4   (3/3 identical runs)
shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
  → 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
plistlib parse: extracted == renderer output  → True
keys: app-sandbox=True; temporary-exception read-only (4 entries); read-write (1 entry);
      network.client absent; network.server absent
```

So the design's factual claim is **CONFIRMED by an independent lane**: `c6e5d058…` *is* the codesign-extracted
inventory of the signed bundle and is reproducible today, while the renderer's output at the same-named path is
`3a2c93d0…` with **identical parsed content** (4 RO / 1 RW / no network keys). The v3 ledger's Step-D comparison
(`:96–101`) genuinely compared the baseline against renderer output.

**Is the framing honest?** Yes. It states the tension without resolving it in its own favour ("plan `:40` calls the
value *rendered* while the v2 provenance shows it was *extracted*", design `:160–162`), routes it to the owner, and
explicitly refuses to convert the finding into "Step D passes" (`:158–163`). OD-1's "Does not authorize: using a
caller-supplied inventory path as C07 evidence in either branch" prevents the reframing from degrading `C07`.

**Is there a reading under which Step D is unambiguous, making deferral wrong?** Yes, one exists: read the clause
literally as a *build-time re-render equality check* — "rendered entitlement policy digest" = the renderer output.
Under that reading the answer is unambiguously OD-1**(b)**, Step D clause 1 fails for generation B, and the only
conformant path is an owner re-anchoring (M1/M2). That reading does **not** let the design avoid owner
adjudication; it mandates it.

**Should the design have refused to defer?** No. Refusing would require treating the digest's provenance as
dispositive of what a frozen plan clause *demands*, which is not sound: a value's origin does not fix a build-time
clause's assertion, and the plan's own traceability row (plan `:1995`) binds the byte-equality to §28. Deciding
either way changes what generation B may assert, and the frozen plan can only be superseded by the owner
(precedent: Owner Ruling B / D4). Deferral is correct on **both** branches.

**Comment 3.1:** OD-1 should state explicitly that spec §7.1 item 2 (`:266`) requires the **complete *signed*
entitlement inventory**, which independently fixes the `C07`/C13 evidence object to the signed bundle's
inventory; OD-1(b) therefore cannot be read as licensing renderer output as `C07` evidence (today that is only
implied by the "Does not authorize" line). **Comment 3.2:** `C07_entitlement_inventory` is a plan/v2-check
identifier — `C07` has **zero** occurrences in the C² spec (its predicates are C1–C16) — so citing it beside
§7.1/§28 is slightly loose; the spec-cited predicate is C13 / §7.1 item 2.

---

### Check 4 — Owner-decision minimality and non-bundling: `PARTIALLY_CONFORMANT`

| OD | Type | Genuinely required? | Scope / smuggled authority | Assessment |
|---|---|---|---|---|
| OD-1 | A/B, security-relevant | yes | clean; explicit "does not authorize" | **required, correctly scoped** |
| OD-2 | Yes/No ("seal generation A") | **partly already covered** | clean; comprehensive non-authorizations | the *sealing* and *non-reusability* of A's F–J artifacts already follow from implementation-spec §6 (`:210–212`, failed attempts sealed, `retry_of`) and from D-3 inadmissibility; only "optionally committing those artifacts verbatim" is a genuinely new action. **Re-scope to that single act.** |
| OD-3 | Yes/No + mechanism | yes | clean but see **B-2** | **required; must be reconciled with §6/§8** |
| OD-4 | A/B, "clarifying" | **arguably already covered** | type/authorization mismatch | spec §7.1 item 2 already names the *signed* inventory and the receipt/C15 side already fixes `run_config_digest`; the design itself says it "adds nothing to the spec". As typed (a spec-interpretation question) it cannot authorize the verifier-side binding its Effect claims to resolve (D-2). |
| OD-5 | Yes/No, refinement | yes (hostname prohibition must be lifted for a local id) | clean | required, correctly scoped |
| OD-6 | A/B, refinement | yes (resourcing/authority for Tier 1) | clean | required; note the chosen tier's *implementation* authorization is implicit only |
| OD-7 | A/B, refinement | yes | clean | required, correctly scoped |

**Non-bundling:** OD-1…OD-7 are individually typed and separately answerable — good. **Comment 4.1:** OD-3 bundles
"authorize generation B" with "choose M1 vs M2"; these are separately answerable decision objects (the plan-change
mechanism is exactly the kind of item the design's own §10 preamble says should not be bundled). Recommend
splitting.

**Missing necessary owner decision.** **B-2** below: the design's two *required* strengthenings (V1, V2) have no
authorizing decision and are plausibly excluded by OD-3's own text.

**Missing decision (non-blocking).** §9 R6 states that `models/`/`output/` being `.gitignore`d "Requires an owner
un-ignore decision under an explicit policy", but R6 is not in §10. Under Tier 0's governed build path
(`stage-b-build-app.sh:11` passes no tool arguments → `roots.model = null`), R6 does not block generation B, so
this is a documentation gap rather than a blocker — but it should be either raised as an OD or explicitly declared
out of scope for generation B.

---

### Check 5 — Spec-change claim: `CONFORMANT` (with comments)

- §28 `:1157–1159` verified verbatim: "A **new executable/app digest is expected** and must create a **new**
  target-safety and repeatability binding rather than pretending the previous digest still governs. The previous
  digest's receipts and artifacts are preserved as historical." This directly supports "no amendment needed under
  OD-1(a)" — §28 already contemplates a new generation with new bindings and preserved history.
- §41 `:1538–1542` verified: offline regeneration + immediate `VALIDATED` re-derivation; nothing requires equality
  with the historical digest.
- Spec's amendment/authority rules: §45 `:1613–1619` ("This Part authorizes nothing beyond governing specification
  revision 6"), §23 explicit stop point, §21 reconsideration triggers — so any C² revision requires owner
  authorization. The design correctly frames revision 7 as owner-gated.
- **§36 does not change the answer.** §36 `:1392–1394`: "repeatability normalization limited to explicitly
  run-variant paths — only the entries that legitimately differ **between in-run repetitions** may be normalized,
  and they must be named explicitly rather than by pattern." The allowance is explicitly **intra-run**; it neither
  permits cross-generation/cross-environment normalization nor imposes cross-environment byte reproduction. The
  design's rejection of `Cellar → /opt/homebrew/opt` normalization (§5.6) is consistent with §36.

**Comment 5.1:** the no-amendment claim under OD-1(a) rests on reading §28's "byte-identical" as mode /
unchanged-renderer invariance. The design discloses this, but a coordinator-authored *interpretation of spec text*
is itself an authority act: to be conformant the interpretation should be recorded as an owner ruling (it is not
currently an OD), or §28 should be cited together with §26 `:1106–1109`, §47.2 `:1700–1702` and §50 `:1761–1766`,
which independently support a new generation without amendment.

---

### Check 6 — Plan-change claim (M1 precedent): `CONFORMANT`

Verified verbatim in `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md`:

- `:493` — heading "## Owner Ruling B — D4 ratified as a spec-correct execution deviation";
- `:495` — "The owner ratified **D4** … as a **spec-correct execution deviation**";
- `:503` — "The frozen historical implementation plan is **not** rewritten. D4 stands as a disclosed …".

Corroborated by the reconciled `COORDINATOR_STATE.md` frozen `:33` ("owner rulings A …, **B (D4 ratified as a
spec-correct execution deviation, frozen plan not rewritten)** and C …"). The v3 plan blob `f6b89017…` is
unchanged at the frozen SHA, so **M1 keeps the frozen plan byte-identical** as claimed, whereas **M2** would mint
revision 10. M1 is indeed the narrowest mechanism consistent with the recorded precedent.

**Comment 6.1:** the precedent is an *execution-deviation ratification* (ratifying a change already executed),
whereas M1 *supersedes an unexecuted requirement clause*. That is a strictly stronger act; the design should
require the owner ruling to (a) name Step D clause 1 explicitly, (b) state that it is superseded for generation B
only, and (c) be recorded in a tracked owner-ruling record — not merely described as "an owner ruling" (design
`:491`).

---

### Check 7 — Two-generation legality: `PARTIALLY_CONFORMANT`

| Design citation (design `:267–269`) | Verdict |
|---|---|
| `CANONICAL_CONTRACTS.md` §1/§6 "Retries are new attempts" | **EXISTS — §1 `:30`**: "Stage attempt … \| Retries are new attempts. The current state is a rebuildable projection." §6 `:151–155` supports via attempt-ID/idempotency-key separation and "Failures and omissions are outputs, not absent rows." (The literal phrase is in §1, not §6; both are accurately described.) |
| implementation spec §2/§6 "creates a new run and never mutates an earlier run"; sealed failed attempts + `retry_of` | **EXISTS** in `docs/implementation-spec-v1.1.md`: §2 `:45–46` "creates a new run and never mutates an earlier run"; §6 `:210–212` "Failed attempts are sealed, new attempt IDs use `retry_of`"; `:323` `retry_of` field; `:407–410` "changed input/config/policy → new run, never …". |
| plan S24 `<run_id>` | **EXISTS** — plan `:110` `docs/gate0/runs/<run_id>/` (and `:1880`). |
| C² §16/§27.4 | **DOES NOT SUPPORT THE CLAIM.** §16 `:816–838` is in-run repeatability for signed-app repetitions; §27.4 `:1135–1137` binds `execution_mode` into the run configuration, receipts, repeatability identity, tracked run-evidence package and target-safety `run_config_digest`. Neither states that creating a new, distinctly identified generation is lawful or is not an authority change. |

**Comment 7.1:** the design missed the sections that *do* say this directly and normatively — §26 `:1106–1109`
("No historical receipt is retroactively promoted, reinterpreted, rewritten, or upgraded") and §47.2 `:1700–1702`
("historical receipts remain **immutable** … their current promotion eligibility … is separately false"), plus
§50 `:1758–1766`. The substantive proposition ("a new generation is not an authority change") therefore **survives**
on three of four citations, but one cited support does not exist as stated.

---

### Check 8 — Stale-state reconciliation conformance: `PARTIALLY_CONFORMANT`

**(a) Are the claimed stale clauses genuinely stale? — `PARTIALLY_CONFORMANT`.**

Lane A's classification (its §5) was validated clause by clause against the frozen SHA; each is genuinely
stale/true-to-class:

- S1 (`:17`) "AUTHORIZED TO BE WRITTEN … implementation itself remains **NOT AUTHORIZED**" — false at the frozen
  SHA: revision 9 was owner-authorized for Tasks 1–20 and executed (`de9085b4`…`eaf1147`, all ancestors of the
  freeze; verified).
- S2 (`:28`) `…REVISION_9_AWAITING_OWNER_APPROVAL` + "must not be executed" — false; the plan's own revision row
  `:28` still reads "awaiting owner approval" (a stale metadata row inside a frozen document).
- S3 (`:27`) "`GOAL_NEEDS_ARCHITECTURE_REVIEW` — awaiting owner approval …" — false; Package 1+ approved at
  `53b9087`, spec revision-5 row.
- S4 (`:14`) v2/Task-9 evidence token — superseded by the v3 run.
- S5 (`:15`) v2 plan presented as "C² implementation plan" — superseded classification is correct.
- S6 (`:16`) v2 phased-authorization bullet — superseded classification is correct.
- S7 (`:38`) diagnostic pointer — WRONG-REF confirmed (see (c)).
- S8 (`:26`) B1/B2/B3 "both" (three enumerated) — partially stale/wording defect confirmed.
- S9 (`:18`) no current controller head — incomplete confirmed.

**However, the reconciliation claim is overstated.** Design finding 13 ("`COORDINATOR_STATE.md` stale in 9 clauses |
**ACCEPTED** — reconciled in this turn") and the ledger `:94` ("9 stale clauses reconciled into
`COORDINATOR_STATE.md`") do not match what the frozen file actually contains. The frozen file adds annotations for
S1 (`:29`), S2 (`:42`), S3 (`:40`), S4 (`:25`), S7 (`:54`) and a new CURRENT bullet (`:43`). It does **not**
annotate S5 or S6 individually (their substance is carried by `:29`), does **not** apply S8's identified
`both → three` correction (frozen `:38` still reads "**both** in `src/gate0/**`" while enumerating B1/B2/B3), and
does **not** add S9's recommended explicit current-controller-head bullet (only `:23` cites `425d4b1`, and only for
maturity). Class: overstated remediation, not a false substantive claim.

**(b) No deletion of any previously present non-empty line — `CONFORMANT` (mechanical).**

Base `git show 425d4b10:docs/gates/gate0/COORDINATOR_STATE.md` = 41 non-empty lines; frozen = 56 non-empty lines.
A line-by-line `grep -Fqx` of every base non-empty line against the frozen file returned **zero missing lines**;
`diff -u` shows insertions only. **0 deletions**, as claimed.

**(c) Did the reconciliation introduce a false claim? — `CONFORMANT` on the three named claims.**

- **Revision-9 authorization:** v3 ledger `:339–341` verified verbatim; `:346–347` names plan blob `f6b89017…`,
  revision 9; `de9085b4`, `90501ce`, `368796d`, `38f9b3f`, `f32d7c5`, `eaf1147` are all ancestors of the frozen
  SHA. TRUE.
- **`origin/main`-only diagnostic pointer:** `git cat-file -e 425d4b10:docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`
  fails ("does not exist"); `origin/main:<path>` = blob `3c94c42ca9c4141dce0bb663fed34ba09aff7b46`, matching the
  annotation exactly. TRUE.
- **Package-1+ approval commit:** `53b9087` = "docs(gate0): governing C2 specification revision 5 (Package 1+ v3
  envelope)", and spec revision-history row 5 records the Package-1+ approval. TRUE.
- **Comment 8.1 (precision):** frozen `:29` asserts "Tasks 1–19 are `DONE`", but the cited v3 ledger's own task
  table (`:596–622`) still marks Task 15 "PARTIAL (fail-closed)" and Task 18 "PLANNED". The narrative supersedes
  the table (Task 18 — COMPLETE `:55`; "B2-22 is CLOSED" `:46`), so the assertion is substantively supported but
  contradicts the source table it rests on. Documentation-hygiene defect in the *cited source*.

**(d) Write-scope / ownership concern — explicit finding.**

- The reconciliation **was within the turn's stated scope**: the run ledger `:3–4` records the task as
  "Gate-0 Stage-B C² v3 reproducibility-recovery **DESIGN + formal state reconciliation**", so updating a
  current-state surface was instructed, not incidental.
- `STATE_MAINTENANCE_PROTOCOL.md` §2 **does not name `COORDINATOR_STATE.md`**; it names
  `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`. §2 assigns global current-state updates to an **independent
  reconciliation agent** and warns that an execution controller "SHOULD NOT normally update the global
  `01_CURRENT_STATE_AND_HANDOFF.md` as part of its own success claim. This avoids self-attestation and
  closeout-SHA recursion."
- `COORDINATOR_STATE.md` is a global Gate-0 current-state surface, and the **same** agent authored the recovery
  design and reconciled the state — including the new bullet at `:43` that asserts the design's own
  `READY_FOR_OWNER_APPROVAL` status, its OD count, and its central corrective finding, and the annotation at `:29`
  that asserts the authorization that the design depends on.
- **Finding 8(d).** This is a **self-attestation-adjacent write** that §2's ownership model is designed to
  prevent. It is not a named prohibition (the file is coordinator-owned by title, and the turn's instruction
  covered state reconciliation), so it is recorded as a **process concern (non-blocking)**, with the recommendation
  that the design's approval step be performed by a party independent of the state-surface edit, and that the file
  gain an explicit "surface owner" line consistent with §2.

---

### Check 9 — Formal-state vocabulary adherence: `PARTIALLY_CONFORMANT`

| Token | Occurrences in the design | Use |
|---|---|---|
| `COMPLETED` | **0** | not used |
| `BLOCKED` | 2 | only inside `GOAL_BLOCKED_TECHNICAL` (`:59`, `:246`) — correct |
| `NOT_EXECUTED` | 2 | `:44`, `:249` — correct |
| `NOT_OBSERVED` | 7 | correct; §11 is a proper `NOT_OBSERVED` register |
| `HISTORICAL_FAILURE` | **0** | not used; the design says "FAILED / terminal, sealed" (`:244`) |
| `NOT_PROMOTED` | **0** | not used |

`HISTORICAL_FAILURE` and `NOT_PROMOTED` occur **nowhere in the entire frozen docs tree** (`git grep` both = empty);
the state surface uses `HISTORICAL STATE` (`COORDINATOR_STATE:11`) and `SUPERSEDED BY`. So of the six tokens the
check names, three are unused and one (`BLOCKED`) appears only inside a compound status token; the design fills the
gap with non-registry terms (`CONFIRMED`, `ACCEPTED`, `FAILED / terminal`). **No misuse that yields a false state**,
and no `PASS` is implied without governing verifier support: `PASS` occurs exactly twice — `:26` "No claim here is
a `PASS`" (an explicit disclaimer) and `:46` "`PASS high-confidence secret scan`" (the workspace verifier's own
line). The nine `CONFIRMED` entries at §2.2 are design-level findings from tracked evidence, not verifier verdicts.

**Comment 9.1:** §3's "Attacks audited and found structurally prevented" and "No lane found a path by which this
recovery shape requires weakening a security or evidence predicate" could be read as an adversarial PASS; both are
hedged and §6 discloses one remaining security-relevant owner decision, so the phrasing is acceptable but could
state `NOT_OBSERVED`-style scope explicitly.

---

### Check 10 — Non-promotion guarantee: `CONFORMANT`

Nothing in the frozen state creates, or can be read as, a Stage-B `PASS`, a `CERTIFIED_CANDIDATE_SHA`, or a Gate-0
promotion:

- Design `:26` "No claim here is a `PASS`"; `:42` `CERTIFIED_CANDIDATE_SHA` "does not exist"; `:43` "Gate promotion |
  none"; `:79` no Gate-0 promotion CONFIRMED; `:500` Gate promotion in the OD-3 non-authorization list; `:577` "does
  not promote Gate 0".
- `COORDINATOR_STATE.md` frozen `:24`, `:25`, `:28`, `:37`, `:41`, `:42`, `:43` each repeat "no Stage-B
  `CERTIFIED_CANDIDATE_SHA`; no Gate promotion", and maturity stays `M3_SYNTHETIC_READY`.
- `git grep CERTIFIED_CANDIDATE_SHA` across the new artifacts returns only disclaimers; no new candidate token,
  no promotion predicate, and spec §51 `:1776–1784` (unchanged) still states that no candidate exists.
- The design's standing token is `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL` (`:574`) — a
  design-approval status, explicitly not an implementation authorization or promotion.

The only promotion-adjacent item is the reproducibility finding itself (`c6e5d058…` reproducible today), which the
design deliberately refuses to convert into a Step-D pass (`:158–163`) and routes to OD-1. **No promotion
guarantee broken.**

---

## 5. BLOCKERS (must be resolved before the design can be approved)

**B-1 — The six discovery lane memos the design cites are absent from the frozen SHA; the frozen state is not
self-contained for its own evidence citations.**

- `git ls-tree -r 958fc4f6` for `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/`
  returns exactly two files: `ledger.md` and `parent-verification.md`. There is **no `lanes/` directory** on disk
  in either the repository root or this certifier worktree; no lane-memo path exists anywhere in the frozen tree.
- The design cites `lanes/<lane-id>.md` pervasively as its evidence surface: §0 `:23–26`, and `A §6` (`:214`),
  `B §Q2/Q3/Q5/Q6` (`:67`, `:204`, `:212`, `:216–217`), `C` (`:203`), `D §M-1/§7/§11.1` (`:85`, `:101`, `:206`,
  `:225`, `:357`), `E §1/§7/§8.2/§9 E-2` (`:208`, `:212`, `:215`, `:225–228`), `F §4/§4.2/§4.3/§5` (`:138`,
  `:202`, `:209–210`, `:229`).
- The memos **do exist and are committed**, but only on six side branches based on `425d4b10`:
  A `82947c9146dce04c75551889facae79d307f2796`, B `5a2b371a7dcc74369fa4e373f0f8899077e66afc`,
  C `c1d1b5eaafd817daf3aea476503b369a5b600891`, D `5670f2af057565ae479b5d2a2f7c63dc5cc93073`,
  E `8233be04ea9b730ba0087f58196d246ef23ce552`, F `1dbdd042f9a4fddc4e747a90cbcb494bdc9c9f73`
  (recorded in ledger `:94–99`). I verified each writes exactly one tracked file
  `docs/agent-runs/<run>/lanes/<lane-id>.md` with a clean worktree — and that **none of those branches contains
  the freeze commit** `958fc4f6`.
- Consequence: (i) the design's lane-derived citations cannot be resolved from the frozen state; (ii) the ledger's
  own deterministic check "Every path referenced by the design exists | PASS (15/15)" (ledger `:133`) is **false**
  for the lane-memo references; (iii) any certifier restricted to the frozen SHA cannot verify those claims at all
  (this lane had to read side branches, which is outside the frozen state).
- **Remediation (mechanical):** commit the six memos into
  `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/` at a new freeze SHA, correct
  ledger `:133`, and re-run the certification wave from that SHA. This is a packaging/integration defect, not a
  defect in the design's substance.

**B-2 — The design's two *required* strengthenings (V1, V2) are authorized by no owner decision, and OD-3's own
scope exclusion plausibly forbids them.**

- §6 `:366–384` states: "The two required additions are **strengthenings**: **V1 — verifier-derived entitlement
  inventory.** The verifier **must** execute `codesign -d --entitlements :-` on the exact bundle whose `app_digest`
  the receipt binds … Fail (`C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`) … Removes the
  producer-authored-boolean path (D-2). **V2 — byte-invariance against a codesign extraction …** Fail
  (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`) …". §8 `:426–427` lists those codes as fail-closed conditions, and
  §5.2 C9/C10 depend on them.
- §10 grants nothing for them: **OD-1** only picks Step D's referent; **OD-2** seals generation A; **OD-3**'s
  "Does not authorize" list expressly includes "**any change to v3 predicates, C13/C15/C12, precedence, the
  terminal sweep, or shared contracts**" (`:499–500`); **OD-4** is typed "(clarifying)" and described as adding
  "nothing to the spec" (`:503–509`).
- Therefore the design simultaneously **requires** V1/V2 and, by OD-3's own exclusion, conditionally **forbids**
  them. Either outcome changes the recovery shape: if V1/V2 are required, an OD must authorize the verifier /
  target-safety-validator implementation and its new failure codes; if they are not, §6's "required additions" and
  §8's failure table must be corrected.
- **Counter-reading available to the coordinator (makes this cheap to close):** if "v3 predicates" is read strictly
  as the spec's C1–C16 v3 walk, `C07_entitlement_inventory` is a target-safety-validator check and OD-3's
  exclusion does not reach V1/V2 — but then OD-3 (or OD-4) must **say so explicitly**, because as written the
  design's own words do not grant it. No new technical work is required; a one-line authorization scope statement
  closes this.

## 6. NON-BLOCKING COMMENTS

1. **§1 snapshot anchor / stale controller head** (Finding 1.1): the design's header declares base `425d4b10` and
   never names the run's frozen SHA `958fc4f6`; §1's "Controller head" row is stale at the frozen SHA (local
   controller = `958fc4f6`, remote = `425d4b10`). Add an explicit "state snapshot anchor SHA" field and restate the
   controller-head row for the freeze.
2. **Uncorroborated measurement** (Finding 1.3/§1): "v3 falsifier+verdict slice `55 passed`" appears in no tracked
   artifact, unlike "1028 passed" (v3 ledger `:59`, `:83`). Cite or drop.
3. **Citation-set incompleteness** (Comment 2.1): the baseline literal also occurs at plan `:1653` and `:1995`;
   `:1995` is the plan's own traceability row binding byte-equality to §28.
4. **Missing direct authority citations** (Comments 2.2 / 7.1): §26 `:1106–1109` and §47.2 `:1700–1702` are the
   strongest authority for the two-generation model and §28's non-amendment reading, yet are never cited; the
   design instead cites `§16/§27.4`, which do not support the proposition.
5. **OD-1 completeness** (Comment 3.1): state explicitly that spec §7.1 item 2's "complete **signed** entitlement
   inventory" independently fixes the C13/`C07` evidence object, so OD-1(b) cannot license renderer output as
   `C07` evidence; and note that `C07` is a plan-level check id, not a C² predicate (Comment 3.2).
6. **OD-2 over-scoping** (Check 4): the sealing/non-reusability of generation A already follows from
   implementation-spec §6 `:210–212` and D-3; re-scope OD-2 to the one new act (committing generation A's artifacts
   verbatim as historical evidence).
7. **OD-4 redundancy / type mismatch** (Check 4): §7.1 item 2 and the receipt/C15 side already largely determine
   the objects it asks about; as a spec-interpretation question it cannot authorize the verifier-side binding its
   stated Effect resolves.
8. **OD-3 bundling** (Comment 4.1): split "authorize generation B" from "choose M1 vs M2".
9. **R6 not elevated** (Check 4): the `models/`/`output/` un-ignore decision is described as an owner decision in
   §9 R6 but omitted from §10; declare it out of scope for Tier 0 or add it as an OD.
10. **Spec-interpretation authority** (Comment 5.1): reading §28's "byte-identical" as mode-invariance should be
    recorded as an owner ruling, not a coordinator inference.
11. **M1 stronger than its precedent** (Comment 6.1): require the M1 ruling to name Step D clause 1, limit the
    supersession to generation B, and live in a tracked owner-ruling record.
12. **Reconciliation overstatement** (Check 8(a)): "9 stale clauses reconciled" is inaccurate — S5/S6 are covered
    only indirectly by `:29`, and S8's `both → three` correction and S9's explicit current-head bullet were not
    applied. Restate as "5 clauses directly annotated; 4 dispositioned without edit".
13. **Task table inconsistency** (Comment 8.1): frozen `:29`'s "Tasks 1–19 are `DONE`" conflicts with the v3
    ledger task table (`:596–622`, Task 15 PARTIAL / Task 18 PLANNED); the narrative supersedes but the table should
    be annotated.
14. **Process: state-surface self-attestation** (Finding 8(d)): the design author also reconciled the global
    Gate-0 state surface, whose new bullet `:43` asserts the design's own status. `STATE_MAINTENANCE_PROTOCOL.md` §2
    does not name `COORDINATOR_STATE.md`, so this is not a violation, but it is contrary to §2's stated
    anti-self-attestation intent; add an explicit surface-owner line and have the approval step performed by an
    independent party.
15. **Ledger path-existence check** (B-1 consequence): ledger `:133` "Every path referenced by the design exists |
    PASS (15/15)" should be corrected to exclude/qualify the `lanes/*.md` references.
16. **Vocabulary gaps** (Check 9): `COMPLETED`, `HISTORICAL_FAILURE`, `NOT_PROMOTED` are unused while the design
    uses `FAILED / terminal` and `CONFIRMED`; if the six-token vocabulary is normative, state which token governs
    generation A's disposition and non-promotion.

## 7. `NOT_OBSERVED` items (this lane)

- `1028 passed, 2 deselected, 0 failed`, `55 passed`, and the workspace-verifier line set — **not independently
  re-measured** (re-running the suite/verifier was not required for authority conformance and could write caches);
  `1028` is peer-corroborated by the v3 ledger, `55` is not corroborated anywhere.
- The historical (baseline-producing) `host-discovery.json` bytes and invocation — not retained anywhere
  observable.
- The historical `Cellar` formula versions at baseline-render time — not recorded (`INSTALL_RECEIPT` timestamps
  only bound present versions).
- The original command that produced `c6e5d058…` — its artifact identity is measured (3/3, re-confirmed by this
  lane) and corroborated by the tracked v2 receipt, but the original invocation is not observed.
- The baseline plist **bytes** — only the digest is recorded.
- Code-level claims in design §3 findings 17–22 and D-1…D-5 (glob ordering, `resolve()` non-strictness, C07 binding,
  `run_config_digest` seam) — outside this lane's authority-conformance scope; **not re-verified** here.
- Independent host/operator reproduction (design R3) and `codesign`/`swift build` internal network behaviour
  (design R7) — not observed, and out of scope for this lane.
- Whether `docs/gate0/runs/` staged artifacts will ever be committed — untracked at the frozen SHA.
- Whether B1/B2/B3 are closed as a set — no durable record found (consistent with lane A S8).

## 8. Final certification verdict

# `NOT_CERTIFIED`

**Reason.** The design's *substantive* authority work is largely sound and, where this lane could re-measure it,
independently reproduced: the baseline-artifact identity reframing is **CONFIRMED** (`c6e5d058…` = codesign
extraction, 3/3, parsed-equal to the renderer output); the requirement provenance claim is **verified**
(the `c6e5d058…` literal and the cross-environment byte-equality requirement exist only in the plan layer, never in
the C² spec); the spec/plan characterisations, the M1 precedent, and the non-promotion guarantee all check out.

Two blockers nevertheless prevent approval:

- **B-1** — the six lane memos that constitute the design's cited evidence surface are **not present at the frozen
  SHA** (and the ledger's "all referenced paths exist" check is false for them), so the integrated frozen state is
  not independently verifiable as presented.
- **B-2** — the design declares V1/V2 *required* strengthenings while granting no owner decision that authorizes
  them and while OD-3 expressly excludes changes to the surfaces they touch; the design's authorization scope is
  therefore internally inconsistent.

Both are cheap to close (commit the lane memos at a new freeze SHA; add an explicit authorization-scope sentence
to OD-3/OD-4). No substantive architectural defect was found that would require redesigning the recovery shape.
