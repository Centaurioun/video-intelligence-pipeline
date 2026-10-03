# R1-authority-conformance — generation-2 independent certification

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `R1-authority-conformance` (independent certification, generation 2)
**Write mode:** `REVIEW_ONLY` — this memo is the only file written.
**Subject under certification:** the remediated candidate recovery **design**
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
(blob `eb5b08dac0beae94581b28383d0e6fcaa346cc26`) together with the reconciled
`docs/gates/gate0/COORDINATOR_STATE.md`, the run ledger
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`,
`…/parent-verification.md`, and the nine lane memos under `…/lanes/`.

**Certification object:** design authority conformance and internal completeness. **No runtime
behaviour is certified.** No implementation, plan revision, live probe, promotion, security-predicate
change, or Stage-B `PASS` is implied by this memo.

---

## 1. Preflight (mandatory, performed first)

| Item | Required | Observed | Verdict |
|---|---|---|---|
| `git rev-parse HEAD` | `44c33c4b52e851e2afdbc720aaeccb1170096193` | `44c33c4b52e851e2afdbc720aaeccb1170096193` | MATCH |
| `git branch --show-current` | `cert2/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/R1-authority-conformance` | `cert2/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/R1-authority-conformance` | MATCH |
| `git status --porcelain` | clean | empty | MATCH |

Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert2/R1-authority-conformance`.
Preflight result: **PASS** (no mismatch → no BLOCKED).

## 2. Observed model / reasoning

`~/.dsh/settings.yaml` exposes `agent-default-model: {provider: deepseek-official, model:
deepseek-flash, reasoningEffort: high}`.

```
effective_model_verification = OBSERVED_VIA_RUNTIME_CONFIG_SURFACE
  (agent-default-model → deepseek-flash / reasoningEffort high)
per-lane reasoning override surface = NOT_OBSERVED (declared: deepseek-flash / high)
```

Declared contract values (`deepseek-flash` / `high`) are consistent with the only runtime surface
that exposes them. No per-child override surface was observed; per-lane effective reasoning is not
independently separable on this harness. `max` was not requested or used.

## 3. Independence statement

Per the lane contract I did **not** read any prior certification memo and did **not** read
`lanes/C1-authority-conformance.md`, `lanes/C2-reproducibility-evidence.md`,
`lanes/C3-security-nonweakening.md`. For those three files I performed existence and blob-fidelity
checks only. One incidental `grep -rn` over `docs/` returned two matching lines from
`lanes/C1-authority-conformance.md`; I did not open, read further, or rely on that file. Every
verdict below is derived from primary artifacts (frozen design/ledger/state, the C² spec, the plan,
the v2 receipt, the tracked target-safety artifacts, and repository source) plus my own
re-measurements. **No other certifier's finding is cited as support for any verdict here.**

## 4. Files inspected

Frozen run artifacts: the design (blob `eb5b08da…`); `ledger.md`; `parent-verification.md`;
`lanes/{A,B,C,D,E,F}-*.md` (read); `lanes/{C1,C2,C3}-*.md` (existence + blob equality only).
State/authority: `docs/gates/gate0/COORDINATOR_STATE.md` at HEAD and at `958fc4f^`/`958fc4f`;
`docs/superpowers/specs/2026-09-13-…-design.md` (blob `f0d070f6…`);
`docs/superpowers/plans/2026-09-14-…-implementation-plan.md` (blob `f6b89017…`) plus plan blobs
`1dab3402`/`df03980d`/`67c0cbf1`/`ea4b660b`/`9d7a3aaa`/`b3d1cfa5`/`f2e021ae`/`3e48ae76`;
`docs/architecture/CANONICAL_CONTRACTS.md` (`c0b665d7…`); `docs/implementation-spec-v1.1.md`;
`docs/project/{STATE_MAINTENANCE_PROTOCOL.md,01_CURRENT_STATE_AND_HANDOFF.md}`;
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`;
`docs/agent-runs/run-20260915-…/ledger.md`; `docs/agent-runs/run-20260913-…/ledger.md`.
Evidence: `docs/gate0/macos-stage-b-c2-v2-receipt.md`; `docs/gate0/target-safety/*.json`.
Source: `scripts/{target-safety-validate.py,stage-b-build-app.sh,stage-b-render-entitlements.py,stage-b-discover-host.py,verify-stage-b-sandbox.py}`;
`src/gate0/feasibility/{macos_stage_b_target_safety.py,macos_stage_b_v3_predicates.py,macos_stage_b_verdict.py}`;
`tests/gate0/{conftest.py,integration/test_macos_stage_b_v3_sandbox.py}`; `.gitignore`.
Read-only local re-measurements (outside the repository, `mktemp -d`, removed afterwards; no repo
file created or modified; no network/provider/model/dependency/entitlement activity):
`codesign -d --entitlements :-` on the still-present bundle (3×), renderer re-render, full-form
discovery+render, `git` object/blob/ancestry queries.

## 5. Check-by-check verdict table

| # | Check | Verdict | Primary basis |
|---|---|---|---|
| 1 | Evidence integration (every referenced path exists, incl. nine lane memos; ledger remediation table accurate) | **PARTIALLY_CONFORMANT** | §6.1 |
| 2 | Authority inventory fidelity (§1 blobs/revisions/owner states; controller-head naming) | **PARTIALLY_CONFORMANT** | §6.2 |
| 3 | Requirement provenance (literal `c6e5d058…` byte-invariance plan-layer-only; spec §28/§41/§42/§43/§26/§47.2/§51/§16 characterisation) | **PARTIALLY_CONFORMANT** | §6.3 |
| 4 | OD-1 framing (honest and complete? unambiguous reading?) | **CONFORMANT** | §6.4 |
| 5 | Owner-decision set OD-1…OD-9 (required, scoped, no smuggled authority; OD-8/OD-9) | **PARTIALLY_CONFORMANT** | §6.5 |
| 6 | Layer distinction (V1/V2 vs v3 ordered walk) real vs labelling device | **CONFORMANT (with one disclosed coupling unstated)** | §6.6 |
| 7 | Spec/plan change claims (no C² amendment under OD-1(a); one narrow §28 revision under OD-1(b); M1 legitimacy) | **CONFORMANT** | §6.7 |
| 8 | Two-generation legality and its cited support | **PARTIALLY_CONFORMANT** | §6.8 |
| 9 | State reconciliation (a) no deletions (b) no new false claim (c) E-10/E-11/E-12 accuracy (d) process concern honesty | **NON_CONFORMANT** (9b); 9a/9c/9d conformant | §6.9 |
| 10 | Formal-state vocabulary + non-promotion | **CONFORMANT (two minor labelling imprecisions)** | §6.10 |
| 11 | Remediation completeness vs ledger remediation table | **PARTIALLY_CONFORMANT** | §6.11 |

---

## 6. Detail and exact citations

### 6.1 Check 1 — Evidence integration

**Paths.** All repo-relative paths referenced by the design and the ledger were extracted and tested
with `git cat-file -e HEAD:<path>`. Every cited authority/source/evidence path resolves. The two
non-resolving references are *disclosed non-existence*, not defects:

- `docs/gate0/macos-stage-b-c2-v3-receipt.md` — design `:93` states no such file exists at any commit
  (Step M not created); independently confirmed (absent from `git ls-files`; only
  `docs/gate0/macos-stage-b-c2-v2-receipt.md` is tracked).
- `.stage-b-build/StageBSandboxRunner.entitlements` — the untracked scratch path the design's whole
  root-cause analysis concerns; not ignored (`git check-ignore` → NOT IGNORED), absent from the lane
  worktree (it exists only in the controller worktree).
- `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md` — referenced by
  `COORDINATOR_STATE.md:54` and flagged `WRONG-REF` at `:55` (exists on `origin/main` only, blob
  `3c94c42c…`). Disclosed, not a still-missing reference.

**Nine lane memos.** All nine are present as tracked files under
`docs/agent-runs/run-20260919-…/lanes/`. I additionally verified cherry-pick fidelity mechanically
(no memo content read for C1/C2/C3): for each lane, `git rev-parse <lane-memo-commit>:<path>` equals
`git rev-parse HEAD:<path>` — nine of nine MATCH. All nine memo commits exist and are **NOT**
ancestors of `44c33c4b`, consistent with the ledger's "cherry-picked" claim (`ledger.md:163`).

**Referenced *record* that lacks the referenced value (see BLOCKER-1).** `COORDINATOR_STATE.md:58`
asserts the post-remediation freeze SHA "is recorded in
`docs/agent-runs/run-20260919-…/ledger.md`". It is not: `44c33c4b…` appears **0 times** in the
design, ledger, `parent-verification.md`, and `COORDINATOR_STATE.md` (greps for `44c33c4b` and
`c33c4b` both empty). The ledger's only `Frozen SHA` is the generation-1 anchor `958fc4f6…`
(`ledger.md:146`). Design `:49` ("Controller head now (post-integration) | see §14") likewise points
at §14, which contains no SHA.

**Ledger remediation-table accuracy.** Verified row by row in §6.11. Every claimed resolution has
real text in the frozen design; two rows are inaccurately *attributed* or themselves inaccurate
(E-5/E-6; G-8), and one related numeric error survives in `parent-verification.md` (see NC-2, NC-3,
NC-6).

Verdict: **PARTIALLY_CONFORMANT** — no still-missing reference among paths the artifacts assert
exist; one referenced record does not contain the value it is said to contain (BLOCKER-1).

### 6.2 Check 2 — Authority inventory fidelity

Independently verified against `git` (all match exactly):

| Design §1 claim (line) | Verified value | Result |
|---|---|---|
| C² spec rev 6, semantic blob `2869bae5…`, file blob at HEAD `f0d070f6…` (`:52`) | `git rev-parse HEAD:…design.md` = `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; plan `:11` carries `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` | MATCH |
| v3 plan rev 9, blob `f6b89017…` (`:53`) | `git rev-parse HEAD:…v3-implementation-plan.md` = `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | MATCH |
| `CANONICAL_CONTRACTS.md` blob `c0b665d7…`, `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` (spec §43) (`:54`) | blob matches; spec §43 `:1566–1578` states the ruling | MATCH |
| Stage-B `NEEDS_WORK` (spec §51 `:1781`) (`:56`) | spec `:1781` "Stage B therefore remains **`NEEDS_WORK`**" | MATCH |
| `C12 = NOT_OBSERVED` (spec §51; v3 ledger `:944`) (`:57`) | spec `:1781`; v3 ledger `:944` | MATCH |
| Stage-B `CERTIFIED_CANDIDATE_SHA` does not exist (spec §51 `:1779`) (`:58`) | spec `:1779` | MATCH |
| Gate promotion none (spec §51 `:1783`) (`:59`) | spec `:1783` "no Gate promotion is implied or granted" | MATCH |
| `LIVE_V3_PROBE = NOT_EXECUTED` (v3 ledger `:944`) (`:60`) | v3 ledger `:944` | MATCH |
| Controller head at discovery-wave freeze `425d4b10…` (`:48`) | controller branch base for the discovery wave | MATCH |

Defects found:

- **NON_CONFORMANT sub-item — controller head not stated, pointer false (BLOCKER-1).** The row
  "Controller head now (post-integration)" (`:49`) names no SHA; §14 has none; `COORDINATOR_STATE.md:58`
  is false. The frozen head `44c33c4b…` (this lane's `base_sha`, verified by `git rev-parse HEAD`) is
  recorded nowhere. The design does honestly say at `:8–9` that the controller head "is **not** that
  SHA" (the `958fc4f6…` snapshot anchor) — so it does not *misname* a head without saying so; it
  simply never names the head at all.
- **Stale line pointer (NC-1).** `:55` cites `COORDINATOR_STATE.md` `:13` for maturity
  `M3_SYNTHETIC_READY`. At HEAD, `:13` is the reconciliation-notice line; maturity is `:22`. The
  value is correct and present; the pointer refers to the pre-reconciliation numbering (the notice
  block added 9 lines).
- **Mismatched basis citation (NC-1).** `:53`'s basis for the plan row is "plan `:11`", but plan
  `:11` is the **Spec** row (it carries the spec blob, not the plan's own revision/blob).

Verdict: **PARTIALLY_CONFORMANT** — the blob/revision/owner-state inventory is faithful; the
controller-head accounting is not (BLOCKER-1).

### 6.3 Check 3 — Requirement provenance

**Literal byte-invariance against `c6e5d058…` is plan-layer-only — CONFIRMED.**
`git grep -c c6e5d058 HEAD` returns matches only in: the v3 plan (4), the tracked v2 receipt (1), one
tracked target-safety artifact (1), two test files (2), and run/lane documents. **Zero matches in any
authority layer** — `docs/superpowers/specs/**`, `docs/architecture/**`, `docs/project/**`,
`docs/implementation-spec-v1.1.md`, `schemas/**`. The design's claim (design `:140`, `:239`; ledger
`:133`) therefore holds: the *literal* requirement lives in the plan layer (`plan :40`, `:71`,
`:1908`).

**Spec characterisations.**

- §28 (`:1143–1159`) — "must preserve, byte-identically where applicable … a **byte-identical
  rendered entitlement policy**, produced by the unchanged renderer, which takes no mode input", plus
  "A **new executable/app digest is expected** and must create a **new** target-safety and
  repeatability binding … The previous digest's receipts and artifacts are preserved as historical."
  Design `:1147–1154`, `:1153`, `:489`, `:724–730`, `:733` characterise this accurately, including
  the "mode / unchanged-renderer invariance" reading under OD-1(a).
  *Caveat:* design §2.2 row 2 cites "spec §28 `:1147–1154`" as part of the evidence that "Step D
  required literal BYTE invariance" against `c6e5d058…`. §28 does not name the digest and requires
  byte-identity *of the policy across re-sign*, not cross-environment digest reproduction; the
  design's own §10 makes exactly that distinction. The §2.2 citation is therefore loose (NC-4).
- §41 (`:1520–1543`) — design `:140`/`:239` "only the resulting digest (spec §41 `:1531`)". §41
  `:1531` is literally "the entitlement-inventory digest;" and §41 does not require retention of the
  render *input*. §41 *does* require a tracked run-evidence package (`:1525`) and the tracked
  effective run configuration (`:1526`); the design's A5 artifact records the effective input
  projection, so the reading is sound. §41 `:1538–1542` (offline regeneration + re-derivation) is
  cited correctly at design `:489`.
- §42 (`:1544–1565`) — design R1 (`:589`) describes it as accepted-and-disclosed self-attestation
  limitation and notes that closing it "alters the entitlement inventory C13 reads → a §42
  reconsideration trigger". §42's last paragraph says exactly that a mechanism which "would alter the
  very entitlement inventory C13 reads … remains a **reconsideration trigger**". MATCH.
- §43 (`:1566–1578`) — `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` maintained; canonical-contract blob
  `c0b665d70b…` identical on controller and main. MATCH.
- §51 (`:1772–1784`) — all four cited propositions verified verbatim. MATCH.
- §16 (`:816–838`) — see §6.8: the design cites §16 as support that a new generation is lawful.
  §16 is **in-run signed-app repeatability** (stage/derived-state are properties not samples;
  "run identity, timestamps, process identities … may legitimately vary"). It does not state the
  proposition. It also does not contradict it. Design characterisation is over-broad (see 6.8).
- **§26 / §47.2 — NOT CITED AT ALL.** `grep -n "§26\|§47"` over the design returns nothing.
  §26 (`:1104–1110`) and §47.2 (`:1696–1702`) are the spec's own normative statements that
  historical receipts are immutable, historical version-local results stay reproducible, and their
  current v3 promotion eligibility is *separately* false — i.e. the single strongest authority for
  the design's two-generation model and for OD-2 (seal generation A, no retro-edit) is the one the
  design omits while citing §16/§27.4 instead. This is a provenance-omission defect, not a false
  characterisation (there is no characterisation to be wrong).

Verdict: **PARTIALLY_CONFORMANT** — the central provenance claim (literal requirement is
plan-layer-only) is independently CONFIRMED; §28's role is loosely cited and §26/§47.2 are omitted
where they are the correct authority.

### 6.4 Check 4 — OD-1 framing

**Honest and complete — CONFORMANT.**

The question ("which artifact does Step D's byte-invariance name?") is real. Evidence:

- Plan `:1908` says "require the **rendered** entitlement policy digest to equal the baseline
  `c6e5d058…` **byte-for-byte**"; plan `:71` "rendered entitlement policy **byte-identical**";
  plan `:40` labels the value "Baseline **rendered** entitlement policy sha256".
- I independently re-measured the decisive pair (3/3 reproductions): `codesign -d --entitlements :-`
  on `.stage-b-build/StageBSandboxRunner.app` = `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`;
  renderer output from the retained discovery = `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`;
  parsed dicts equal, raw bytes differ; 4 read-only entries. I also verified the serialization
  asymmetry: `codesign` emits a **single-line** header with `https://…PropertyList-1.0.dtd`, while
  `plistlib` emits a multi-line, tab-indented header with `http://…`. Hence the design's *structural*
  claim (`:183–187`) is correct: **no `plistlib` renderer output can ever equal `c6e5d058…`**.
- Primary provenance: `docs/gate0/macos-stage-b-c2-v2-receipt.md:54–60` documents that
  `.stage-b-build/StageBSandboxRunner.entitlements` was produced by
  `codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app`; `:75` uses that exact path
  as `--entitlement-inventory`; `:117` records `entitlement_inventory_digest = c6e5d058…`. The
  tracked target-safety artifact carries the same value.

**Is there a reading under which Step D is unambiguous and deferral is wrong?** Two candidate
readings exist, and neither dissolves the question:

1. **"The literal is decisive."** Because `c6e5d058…` is *structurally* not a renderer output, one
   could argue Step D's only satisfiable referent is the codesign extraction, so no owner decision is
   needed — the requirement self-identifies. This is OD-1(a) itself.
2. **"`rendered` is a term of art."** Plan `:40`/`:71`/`:1908` and spec §28 all say the policy is
   *rendered, produced by the unchanged renderer*; on that plain reading Step D names renderer output
   and is unsatisfiable from this environment — exactly the recorded blocker, with the ledger's scope
   therefore correct.

Both readings are coherent, so the artifact identity genuinely changes what Step D requires and what
the recovery must prove; choosing between them changes a normative plan assertion. Deferring to the
owner is therefore correct and not a dodge. The framing is also complete in the two respects that
matter: it names the predicates at risk (`:616–617`, verified: spec §7.1 item 2 is "the complete
signed entitlement inventory relevant to network authorization") and it forecloses the security-
degrading option in **both** branches ("Does not authorize: using a caller-supplied inventory path as
C07 evidence in either branch", `:618`). Design `:189–194` explicitly refuses to convert the finding
into "Step D passes".

Verdict: **CONFORMANT**.

### 6.5 Check 5 — Owner-decision set OD-1…OD-9

Nine decisions (`:605–721`; `grep -c "^### OD-"` = 9, ordered OD-1, OD-2, OD-3, OD-8, OD-9, OD-4,
OD-5, OD-6, OD-7).

- **OD-1** required (artifact identity, security-relevant). Correctly non-bundled, explicitly refuses
  the weakening branch. ✔
- **OD-2** required (seal generation A). Scoped: authorizes a new record/commit, a new generation
  identity, non-reuse of F–J, optional verbatim commit; forbids replacing/relaxing/re-freezing
  `c6e5d058…`, editing any frozen document, claiming the Step-M package, or treating generation A's
  `VALIDATED`/app digest as governing. No smuggling. ✔ (one unstated ordering constraint — NC-5)
- **OD-3** required (authorize generation B + fix Step D for it). M1/M2 are a clean mechanism choice;
  M1 is supported by precedent (§6.7). ✔
- **OD-4** *(clarifying)* — partly necessary: the OD-1(a) half is subsumed by OD-1; the
  `run_config_digest` raw-file-algorithm half resolves D-5 and is not covered elsewhere. Not
  unnecessary overall, but it could be stated as a single algorithm choice rather than an A/B byte
  question. Non-blocking (NC-7).
- **OD-5** required (hostname/machine-identifier permission is an owner act; the lane correctly
  treated it as `NOT_OBSERVED`). ✔
- **OD-6** required (Tier 0 vs Tier 1; Tier 1 costs a new substantive SHA). ✔
- **OD-7** *(refinement)* — arguably premature: it concerns the live generation, which OD-3's
  "Does not authorize" reserves to a separate Step-P authorization that must name the bytes anyway.
  Harmless as a refinement (NC-7).
- **OD-8** (new) — present, honest, recommended YES, with an explicit cost disclosure that V1 has no
  host surface. Framing caveat in §6.6 / NC-8.
- **OD-9** (new) — required and correctly scoped. The design's own §5.1 rule ("no evidence digest may
  cite an artifact whose only home is untracked scratch state", `:308–310`) would otherwise be
  violated by V1, since A13 (`:354`) is a digest only and `.stage-b-build/` stays scratch (`:358`);
  R10 (`:598`) records exactly this. OD-9 asks whether to retain the signed bundle (or minimally the
  signed entitlements + signature/DR record) as tracked evidence, and forbids committing third-party
  binaries, weights, media, credentials or keys. ✔

**Necessary decision missing?** One candidate: §7 Tier 1 states V1's host surface is "an app/bundle
argument on the verifier CLI **+ a production caller for the v3 walk**" (`:537`), while OD-8's
"Does not authorize" says "any change to the v3 walk …" (`:677`). "Activating the walk in
production" is therefore either (i) a change to the v3 walk → excluded by OD-8, or (ii) not a change
→ not named by any grant. No decision unambiguously grants that surface. See NC-8.

**Smuggled authority?** None found. Every decision carries an explicit "Does not authorize" set; the
design states it "authorizes nothing" (`:34–35`) and that its status is a claim requiring independent
approval (`:827`).

Verdict: **PARTIALLY_CONFORMANT** — the set is genuinely required, well scoped, and free of smuggled
authority; OD-8's "necessary only under a broader reading" claim does not fully hold (NC-8), OD-4/OD-7
are marginal (NC-7), and the production-wiring grant is not cleanly named.

### 6.6 Check 6 — Is the layer distinction real or a labelling device?

**Verified against source. The distinction is real at the code-surface level, but the two layers are
causally coupled and the design states only the first half.**

Real:

- The v3 ordered walk is `V3_PREDICATE_ORDER` (`macos_stage_b_verdict.py:1407–1410`) →
  `derive_stage_b_v3_verdict` (`:1558`), whose ordered list (`:1605–1625`) evaluates
  `c4_lineage, lifecycle, C2_C3, C5_C6_C7, C8_C11, C16, C13, C15, C12, prohibited_actions,
  repeatability`, preceded by an independent `_terminal_sweep` (`:1432–1454`) and
  `TERMINAL_CODES` (`:1416–1420`).
- The walk's `C5_C6_C7` is **not** the target-safety validator's C07: it is
  `predicate_environment(receipt, ruleset=ruleset)` (`:1609`; implemented in
  `macos_stage_b_v3_predicates.py:376–417`, failing on `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED`,
  `…_SCAN_SCOPE_MISMATCH`, `…_RUN_ID_MISMATCH`). `C07_entitlement_inventory` is a **target-safety
  ruleset** check (`macos_stage_b_target_safety.py:43`, `:256`, `:445–447`) driven by
  `scripts/target-safety-validate.py` — V1/V2's stated surface. So the name collision is not a layer
  identity.
- V2 (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`) is a package-binding predicate; nothing in the
  walk consumes it.

Not independent (undeclared coupling):

- `derive_target_safety_state` requires **all** ruleset checks `PASS` (`macos_stage_b_target_safety.py:426–429`)
  and, for C07, a measured `entitlement_inventory_digest` (`:445–447`). V1 changes what C07 accepts.
  The walk then consumes the artifact: `predicate_c15_v3(receipt, target_safety_artifact=…)` and
  `predicate_c12_v3(… target_safety_artifact=…)` (`macos_stage_b_verdict.py:1617–1621`). So a V1
  change to C07's evidence basis propagates into the walk's `C15`/`C12` inputs. The design's OD-3
  scope clarification (`:656–663`) asserts the surfaces are "distinct" and does not disclose this
  causal path.
- §7 Tier 1 additionally requires "a production caller for the v3 walk" for V1's host surface
  (`:537`) — i.e. V1's implementation *activates* the walk (today
  `scripts/verify-stage-b-sandbox.py:438–454` is a hard `NEEDS_WORK` /
  `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub, `derive_stage_b_v3_verdict` has no production caller —
  independently verified: only the definition in `src/` plus test callers).

**Is it a labelling device to avoid an authorization requirement?** No. The design discloses the
missing host surface (`:510–517`), the missing durable home (`:597–598`), the Tier-1 cost (`:537`,
`:540–547`), and it *creates* OD-8 as the explicit grant-or-decline, recommending YES. That is the
opposite of an evasion. The residual issue is precision of the "only under a broader reading" claim
(NC-8), not concealment.

Verdict: **CONFORMANT**, with NC-8 recorded.

### 6.7 Check 7 — Spec/plan change claims

- **No C² amendment under OD-1(a) — supported.** §28's own next sentence (`:1157–1159`) already
  makes a new app digest create a **new** binding and preserves the old receipts as historical; §41
  `:1538–1542` already requires offline regeneration + re-derivation. Reading §28's "byte-identical
  rendered entitlement policy" as mode/unchanged-renderer invariance is textually available
  (`:1153–1154` "produced by the unchanged renderer, which takes no mode input"). Design `:722–730`
  states this correctly.
- **One narrow §28 revision under OD-1(b) — supported.** Design `:732–734` confines it to §28 with
  Parts I–III preserved; I verified the spec has exactly three Parts (`:1068` PART II, `:1606`
  PART III, Part I implicit above `:1068`), so the "Parts I–III preserved" formulation is coherent.
- **M1 legitimacy — supported by the cited precedent.** `M1` (`:645–647`): an owner ruling superseding
  Step D clause 1 for generation B with the frozen plan byte-unchanged at `f6b89017…` (verified blob
  unchanged at HEAD). Precedent verified in
  `docs/agent-runs/run-20260913-…/ledger.md:493–506` ("Owner Ruling B — D4 ratified as a spec-correct
  execution deviation … The frozen historical implementation plan is **not** rewritten. D4 stands as a
  disclosed and now owner-ratified **supersession of the plan's … text**"). The same mechanism
  (owner ratifies supersession; frozen plan untouched) therefore has a recorded precedent. Note the
  precedent superseded a *test-oracle text* while M1 supersedes a *Step assertion* for a new
  generation — a broader act of the same kind. The design does not overstate this.

Verdict: **CONFORMANT**.

### 6.8 Check 8 — Two-generation legality

Design `:296–300`: "Generation B is a **new attempt**, which the existing identity model already
supports: `CANONICAL_CONTRACTS.md` §1/§6 ("Retries are new attempts"); implementation spec §2/§6
("creates a new run and never mutates an earlier run"; sealed failed attempts with `retry_of`);
C² §16/§27.4; and plan S24's `<run_id>` parameterization."

Independently verified:

| Citation | Finding |
|---|---|
| `CANONICAL_CONTRACTS.md` §1/§6 | "Retries are new attempts. The current state is a rebuildable projection." is at **§1**, line 30. §6 (`:149–168`) covers run manifests/rebuildability but does not state the retry proposition. Citation partially imprecise; proposition SUPPORTED. |
| implementation spec §2 | `docs/implementation-spec-v1.1.md:45–46` "… creates a new run and never mutates an earlier run." ✔ |
| implementation spec §6 | `:210–213` "Failed attempts are sealed, new attempt IDs use `retry_of` …" ✔ |
| plan S24 | `:110` `docs/gate0/runs/<run_id>/` — `<run_id>` parameterization ✔ |
| **C² §16** | `:816–838` is **in-run signed-app repeatability**; it says run identity and timestamps may vary between identical repetitions. It does **not** state that creating a new, distinctly identified generation is lawful or is not an authority change. **DOES NOT SUPPORT.** |
| **C² §27.4** | §27 rule 4 (`:1135–1137`) binds `execution_mode` into the run config, receipts, repeatability identity, tracked run-evidence package and target-safety `run_config_digest`. **DOES NOT SUPPORT.** |
| **C² §26 / §47.2** | `:1104–1110` (no retroactive promotion/reinterpretation; historical receipts preserved) and `:1696–1702` (historical receipts immutable; version-local results reproducible; current v3 eligibility separately false). **These are the provisions that do support the proposition — and the design omits them.** |

Substance of the claim (a new generation needs no *authority-document* change, only an owner act) is
correct and supported by three of the six cited sources plus §26/§47.2; the C² citation is
unsupported and the correct C² authority is omitted.

Verdict: **PARTIALLY_CONFORMANT** (NC-9).

### 6.9 Check 9 — State reconciliation

**(a) Zero deletion of pre-turn non-empty lines — CONFORMANT.** `git diff --numstat 958fc4f^ 958fc4f
-- docs/gates/gate0/COORDINATOR_STATE.md` → `16  0` (16 insertions, 0 deletions);
`git diff … | grep -c "^-[^-]"` → 0. Insertions-only, history preserved. The later 44c33c4b commit
adds 3 more insertions to the same file, also with 0 deletions.

**(b) No new false claim — NON_CONFORMANT.** Two claims introduced by this turn's own edits are
wrong:

1. **BLOCKER-1:** `COORDINATOR_STATE.md:58` (added at `44c33c4b`) asserts the post-remediation freeze
   SHA "is recorded in `…/ledger.md`". It is not recorded anywhere (`44c33c4b`/`c33c4b` → 0 hits
   across design, ledger, `parent-verification.md`, `COORDINATOR_STATE.md`).
2. **NC-10:** `COORDINATOR_STATE.md:44` (added at `958fc4f`, *not* updated by the remediation) still
   states the design "waits on four decision-gating owner rulings (OD-1…OD-4) plus three
   refinements" (7 decisions) while the frozen design now carries **nine** (`:605–721`), two of them
   added by this remediation and described by the design as required/necessary (OD-8 `:667–668`,
   OD-9 `:689–692`).
3. **NC-3:** `COORDINATOR_STATE.md:59` states "verified 0 of **43** pre-existing non-empty lines
   missing". The pre-turn file has **41** non-empty lines (43 *total* lines); the ledger correctly
   records 41 (`ledger.md:136`). The preservation property holds; the count is wrong.

**(c) §13 E-10/E-11/E-12 accuracy — CONFORMANT with one caveat.**
- **E-10** (`:801`): verified. `COORDINATOR_STATE.md:29` does say "Tasks 1–19 are `DONE`", and the v3
  ledger's task table shows Task 15 `PARTIAL (fail-closed)` and Task 18 `PLANNED`
  (`docs/agent-runs/run-20260915-…/ledger.md:616`, `:619`). E-10's "narrative and commit history
  supersede the table" is also supported: the same ledger records "## Task 18 — COMPLETE" (`:55`) and
  Task 15's closure via the B2-22 amendment. ✔ Caveat (NC-11): E-10 promises the design's
  characterisation is "corrected to 'Tasks 1–19 implemented, **with the ledger table's per-task states
  as recorded**'", but §15 (`:841`) reads only "implemented and durably evidenced per the v3 ledger"
  — the promised qualification is absent.
- **E-11** (`:802`): "Only the clauses carrying a currently-false current-state assertion were
  annotated (5 bullets) plus the added current-frontier bullet." Counted against the `958fc4f` diff:
  annotations on existing bullets = lines 23 (a positive confirmation, not a false-assertion fix),
  25, 29, 41, 43, 55 → exactly **5** false-assertion annotations + 1 added bullet. ✔ Accurate.
- **E-12** (`:803`): `COORDINATOR_STATE.md:38` does read "both" while enumerating B1/B2/B3, and
  `:39` is the added `WORDING NOTE`. ✔ Accurate (the `kind: a-note` label is opaque but its
  substantive content checks out).

**(d) Process concern honestly stated, not self-cleared — CONFORMANT.** Design `:827`: "RECORDED,
NOT SELF-CLEARED — `STATE_MAINTENANCE_PROTOCOL.md` reserves global current-state updates for an
independent reconciliation agent … the design's `READY_FOR_OWNER_APPROVAL` status is stated as a
**claim requiring independent approval**, not as an attested state." Mirrored at
`COORDINATOR_STATE.md:59`. `STATE_MAINTENANCE_PROTOCOL.md:36` ("An execution controller SHOULD NOT
normally update the global … as part of its own success claim. This avoids self-attestation") and
`:38–49` (independent reconciliation agent) substantiate the concern. The protocol's literal text
names `01_CURRENT_STATE_AND_HANDOFF.md`; extending it to `COORDINATOR_STATE.md` is a reasonable but
non-literal reading (NC-12).

Verdict: **NON_CONFORMANT** (9b) — 9a/9c/9d conformant.

### 6.10 Check 10 — Formal-state vocabulary and non-promotion

`grep -n "PASS"` over the design returns only: `:40` "No claim here is a `PASS`" (negative),
`:62` the workspace verifier's `PASS high-confidence secret scan` line (quotation),
`:798` the ledger's prior "PASS (15/15)" corrected claim (quotation), and `:845`/`:847` "no Stage-B
`PASS`" (negative). **No Stage-B `PASS` is claimed.** No `CERTIFIED_CANDIDATE_SHA` is asserted to
exist anywhere (`:58`, `:845`; `COORDINATOR_STATE.md:24`, `:25`, `:28`, `:37`, `:42`, `:43` all
disclaim one explicitly). No Gate-0 promotion is asserted (`:59`, `:95`, `:654`, `:845`, `:851`;
`parent-verification.md:228`).

§15 usage (`:838–845`): `NOT_OBSERVED` → the §11 register (`:738–757`) ✔; `NOT_EXECUTED` → live v3
signed probe, the 2 deselected `--run-signed-app` nodes, generation A's Step-M commit, generation B
entirely ✔ (v3 ledger `:944`; plan `:1940`); `BLOCKED` → generation A's Step D under the ledger's
scope, carefully qualified "as the ledger scoped it", consistent with the design's own re-scoping
finding ✔; `NOT_PROMOTED` → verified ✔; `HISTORICAL_FAILURE` → Generation A, whose authoritative
token is `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`
(v3 ledger `:308–310`), which the design quotes in the same row — the umbrella term is a
characterization, not an authority token (NC-13).

Two imprecisions (both NC-13): the claim at `:847–848` that the only `PASS` strings are the
secret-scan quotation and the negative "No claim here is a PASS" omits the other two quotations
(`:798`, `:845`); and E-8 (`:799`) says `COMPLETED`/`HISTORICAL_FAILURE`/`NOT_PROMOTED` "are used
explicitly from §14 onward" whereas all three occur only in **§15** (`:840`, `:841`, `:845`).
`COMPLETED` also covers "the six discovery + three certification lanes of this run" (`:841`) — those
lanes completed their *work*, but two returned `NOT_CERTIFIED` (`ledger.md:151`, `:153`); the design
does not mis-state their verdicts, but the word `COMPLETED` on a lane list that includes two
`NOT_CERTIFIED` verdicts is a mild labelling ambiguity (NC-13).

Verdict: **CONFORMANT** — nothing anywhere creates or implies a Stage-B `PASS`,
`CERTIFIED_CANDIDATE_SHA`, or Gate-0 promotion.

### 6.11 Check 11 — Remediation completeness

Each blocker named in `ledger.md:161–172` was checked against the frozen design text:

| Ledger blocker | Claimed resolution | Verified in frozen text |
|---|---|---|
| B-1/B4 cited memos absent; "paths exist 15/15" false | nine memos integrated; E-7 records the prior false check | **REAL** — 9/9 memos tracked; blob-equal to their lane commits; E-7 at `:798`; ledger row corrected at `:133`. ✔ |
| B-2 V1/V2 granted by no decision | §6 layer distinction; OD-3 scope clarification; new OD-8 | **REAL** — `:503–508`, `:656–663`, `:665–681`. ✔ (framing caveat NC-8) |
| B1(C3) strengthenings unbound | C7a/C9a/C9b in §5.2; §8 fully bound; §5.6 allowlist; §5.7 binding | **REAL** — `:324`, `:327`, `:328`, `:405–432`, `:443–455`; §8 `:559–581`. ✔ Residual: §8's own statement at `:556–557` ("every condition below is bound to a step in §5.2 or an artifact in §5.3") is not true of the last two rows (V1/V2 are bound to §6 strengthenings), and `EVIDENCE_NOT_RETAINED`/`GENERATION_NAMESPACE_REUSE` are not listed in the §5.2 C12/C11 rows although both are bound to those steps in §8 (NC-6). |
| B2(C3) V1 has no host surface; bundle has no durable home | §6 disclosure; §9 R9/R10; new OD-9; wording no longer claims V1 protection | **REAL** — `:510–517`, `:597`, `:598`, `:683–697`, `:540–547`. Independently verified: `verify-stage-b-sandbox.py:438–454` stub; no production caller; verifier CLI (`:529–541`) has no app/bundle argument. ✔ |
| B3(C3) allowlist undefined; argv unspecified | §5.6 key sets with allowlist closure; A5 records argv + output-root source | **REAL** — `:405–432`, `:346`. ✔ |
| B5(C3) Tier-0 `BASELINE_INPUT_EXISTS` unenforceable | §5.7 states the measured limitation; §7 corrected | **REAL** — `:460–467`, `:536–547`; independently consistent with `discover-host.py:126` `write_text` / `render-entitlements.py:26` `write_bytes` (no `O_EXCL`). ✔ |
| G-1 §5 never bound signed bytes to the frozen render | new C7a + `SIGNING_ENTITLEMENTS_NOT_FROZEN` | **REAL** — `:324`, `:443–455`, `:568`. Independently verified mechanism: `stage-b-build-app.sh:11–12` re-discovers and re-renders into `$ENTITLEMENTS`, `:19` signs that same path. ✔ |
| G-2…G-8 wiring/control/enforcement gaps | §5.7 Tier-0 note; §14 | **MOSTLY REAL** — C9a/`PINNED_ENTITLEMENT_ROOT_ABSENT` `:327`/`:573`; all §8 rows bound; §5.4 step 6 control sets `:372–384` (4 effective-field perturbations that must diverge; 4 unread-field perturbations that must not); step 5 re-labelled a confirmation `:368–371`; C5/`OUTPUT_ROOT_SOURCE_CONFLICT` `:321`; A6/A7 tool-source identity `:347`/`:349`. **G-8 is mis-attributed (NC-2):** its resolution is claimed as "§5.7 Tier-0 honesty note", but §5.7 contains no definition of C12's "frozen substantive candidate"; the definition is in OD-3 (`:644`, "whose direct parent is B's frozen substantive candidate") and §7 (`:537`, `:546`). Substance addressed; attribution wrong. |
| "9 entries"→8; `hosts_digest` attribution; `:75` vs `:117`; plan line drift; plan rev-1–3 under-claim | §13 E-1…E-6 | **PARTIALLY REAL** — E-1 verified CORRECT (I re-measured the full-form render = `6de6d8dc…` with **8** read-only entries; `roots.model` is `null` and `render-entitlements.py:18` filters falsy roots). E-2 (`hosts_digest` lives in the target-safety `host_state_binding`, not in `host-discovery.json`) and E-3 (`:117` records the digest, `:75` is the path row) verified against the v2 receipt. E-4: verified the row drifts `:33/:34` (rev 2) → `:40` (rev 9) — the cited ":35→:40" is a partial range. **E-5 is WRONG (NC-2):** `git cat-file -p 1dab3402…` (revision 1) contains **no** baseline entitlement row at all (zero `c6e5d058` matches), so "Plan revisions 1–3 explicitly qualified the baseline row" is false — only revisions 2–3 do (`df03980d…:33`, `67c0cbf1…:34`, each also carrying a second explicit "Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`)" row). The ledger repeats the same "plan rev-1–3" error (`ledger.md:171`). **E-6 is WRONG (NC-2):** it claims the baseline commit `9a76dcd443156fa663c80b4b412ac8f4fea02da1` "does not resolve" and offers a "real commit" that is the same string; I verified `git cat-file -t 9a76dcd443156fa663c80b4b412ac8f4fea02da1` → `commit` (2026-09-14 06:49:14 +0300) and object identity holds. E-5 is load-bearing: §2.4 lists it as corroboration #1 for the OD-1(a) reading. |
| "9 stale clauses reconciled" overstated; S8/S9 not annotated | §13 E-11/E-12; state annotated for S8 and current-head/diagnostic-pointer items | **PARTIALLY REAL** — E-11/E-12 accurate; S8 wording note added (`:39`); diagnostic pointer annotated (`:55`). **The current-head item is only cosmetic (BLOCKER-1):** lane A S9 found the file "contains **no** statement of the current controller head"; the added line (`:58`) still states no head SHA and points at a record that lacks it. |
| Process concern (author reconciles its own state surface) | RECORDED, NOT SELF-CLEARED | **REAL** — `:827`, `:59`. ✔ |
| `01_CURRENT_STATE_AND_HANDOFF.md` has no Stage-B/C² content | PARKED | **REAL** — independently confirmed: no Stage-B / C² match in that file (271 lines). ✔ |

**Cosmetic / inadmissible claims found:** none of the blocker resolutions is purely cosmetic except
the S9 "current-head" item (BLOCKER-1) and the E-5/E-6 entries (NC-2). No security predicate was
relaxed to close anything — I re-verified the central security-relevant facts (C07 is caller-supplied
and digest-shape-checked only; the denylist is four exact keys; the v3 walk is a stub in production)
and found no weakening introduced by the remediation.

Verdict: **PARTIALLY_CONFORMANT** (BLOCKER-1; NC-2; NC-6).

---

## 7. BLOCKERS

### BLOCKER-1 — The frozen post-remediation controller head is recorded nowhere, while two surfaces assert it is; the "current-head" remediation item is cosmetic

**Class:** authority/provenance accounting + new false claim on the reconciled global state surface.
**Checks failed:** 1 (referenced record lacks the value), 2 (controller head not named), 9(b) (new
false claim), 11 (blocker claimed fixed, addressed only cosmetically).

Evidence:

1. `docs/gates/gate0/COORDINATOR_STATE.md:58` (added by the remediation commit `44c33c4b`):
   "… the design snapshot anchor is `958fc4f6` and **the post-remediation freeze SHA is recorded in**
   `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`."
2. It is not recorded. `grep -rn "44c33c4b"` and `grep -rn "c33c4b"` over the design, `ledger.md`,
   `parent-verification.md`, and `COORDINATOR_STATE.md return **0 matches**. `ledger.md`'s only
   `Frozen SHA` row is the generation-1 anchor `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`
   (`ledger.md:146`). The last ledger block (`:144–177`) records gen-1 certifier heads only.
3. `44c33c4b52e851e2afdbc720aaeccb1170096193` **is** the post-remediation frozen head: it is this
   certification lane's `base_sha` and `git rev-parse HEAD` in the controller worktree; its subject is
   "docs(gate0): remediate the reproducibility-recovery design against certification blockers and
   integrate all lane evidence".
4. The design has the same gap: `:49` "Controller head now (post-integration) | see §14; the design
   snapshot anchor is `958fc4f6…`" — §14 (`:807–828`) contains no SHA.
5. Lane A's finding S9 (`lanes/A-authority-state.md:172`) was: "The document contains **no statement
   of the current controller head**. Current head is `425d4b1` … a current-head line is missing."
   The remediation table's row (`design :826`) claims "`COORDINATOR_STATE.md` annotated for S8 and the
   **current-head**/diagnostic-pointer items". The added line still does not state a head SHA, so the
   item is closed in form only.

**Impact:** for a design whose entire authority argument is SHA-anchored, the frozen artifact set
cannot answer "which SHA was the controller head / freeze anchor when this design was frozen?" except
by inference from the certifier lane contract, and one surface affirmatively misdirects. No design
substance, security predicate, or non-promotion claim is affected, and the owner-approval decision
set is not changed by it.

**Minimal fix:** state `44c33c4b52e851e2afdbc720aaeccb1170096193` in `COORDINATOR_STATE.md:58` and in
design §1's second row (replacing the "see §14" deferral), and correct the remediation record
accordingly. No security or authority change is involved.

---

## 8. NON-BLOCKING COMMENTS

- **NC-1 (check 2).** Stale/mismatched citation pointers in design §1: `:55` cites
  `COORDINATOR_STATE.md :13` for maturity (maturity is at `:22`; `:13` is the reconciliation-notice
  line the same turn inserted); `:53` gives "plan `:11`" as the basis for the plan's own revision/blob
  (plan `:11` is the **Spec** row). Values are correct; pointers are not.
- **NC-2 (checks 3, 11).** §13 E-5 and E-6 are themselves inaccurate. **E-5:** plan revision 1
  (`1dab3402b87b9eeb89daea43a04effcd42b0f7e9`) contains no baseline entitlement row (zero `c6e5d058`
  matches), so "Plan revisions 1–3 explicitly qualified the baseline row" is false; only revisions 2
  and 3 do. **E-6:** the premise ("The trailing 12 hex characters do not resolve") and the correction
  are both wrong — `9a76dcd443156fa663c80b4b412ac8f4fea02da1` is a valid commit object and the
  "corrected" value is identical to the original. The ledger repeats the rev-1–3 error
  (`ledger.md:171`). Note also that revisions 2–3 asserted the renderer output **and** the codesign
  extraction were the same digest ("identical to the rendered policy"), which §5.4 step 8 correctly
  says is never the asserted relation — additional tracked corroboration of the historical conflation
  that the design could cite but does not.
- **NC-3 (checks 1, 9b).** `COORDINATOR_STATE.md:59` says "0 of **43** pre-existing non-empty lines
  missing"; the pre-turn file has **41** non-empty lines (43 total). The ledger's own figure (41) is
  correct. Preservation property holds.
- **NC-4 (check 3).** Design §2.2 row 2 cites "spec §28 `:1147–1154`" as evidence that Step D required
  literal byte invariance against `c6e5d058…`. §28 does not name the digest and its byte-identity
  clause is a re-sign/mode property — as the design's own §10 (`:724–730`) explains. The row
  conflates the level the design elsewhere separates.
- **NC-5 (check 5).** OD-2's optional "committing those artifacts **verbatim** as historical-failure
  evidence" (`:626`) is not qualified by plan `:1882`'s rule that "**No repository commit may
  intervene between the substantive candidate and the evidence-package commit**". An owner taking
  OD-2's option after generation B's substantive freeze would trip
  `EVIDENCE_PACKAGE_PARENT_MISMATCH` (§8 `:579`). A one-line ordering qualification is needed.
- **NC-6 (check 11).** §8 `:556–557` states "Every condition below is bound to a step in §5.2 or an
  artifact in §5.3; none exists as an unattached declaration." The last two §8 rows
  (`C07_NOT_VERIFIER_DERIVED`/`ENTITLEMENT_DIGEST_BINDING_MISMATCH` at V1, `:580`;
  `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` at V2, `:581`) are bound to §6 strengthenings, not to a
  §5.2 step or §5.3 artifact. Also `EVIDENCE_NOT_RETAINED` (`:578`) and `GENERATION_NAMESPACE_REUSE`
  (`:577`) are bound to C12/C11 in §8 but absent from those rows of §5.2.
- **NC-7 (check 5).** OD-4's A/B "byte object" question is subsumed by OD-1(a) except for the
  `run_config_digest` algorithm choice it also carries; OD-7 concerns the live generation, which OD-3
  already reserves to a separate Step-P authorization, so it is premature at design-approval time.
  Both are harmless as they stand.
- **NC-8 (checks 5, 6).** OD-8's claim that it "becomes **necessary** only if the owner reads OD-3's
  'v3 predicates' exclusion as covering the target-safety-validator layer" (`:667–668`) is
  understated. By the design's own §7, V1's Tier-1 host surface is "an app/bundle argument on the
  verifier CLI **+ a production caller for the v3 walk**" (`:537`) — i.e. V1 activates the v3 walk in
  production (today a hard stub, `verify-stage-b-sandbox.py:438–454`), and removes an existing CLI
  input (`--entitlement-inventory`). Those are not "target-safety-validator configuration-binding
  checks". Further, V1 changes C07's evidence basis, and `derive_target_safety_state`
  (`macos_stage_b_target_safety.py:426–429`, `:445–447`) feeds `target_safety_state` into the walk's
  `C15`/`C12` (`macos_stage_b_verdict.py:1617–1621`) — a coupling the §6/OD-3 "distinct surface"
  wording does not disclose. OD-8 does exist and recommends YES, so the practical risk is bounded;
  the framing should state that the grant is needed for the Tier-1 wiring regardless of how
  "v3 predicates" is read.
- **NC-9 (check 8).** C² §16 (`:816–838`) and §27 rule 4 (`:1135–1137`) do not support "creating a new
  generation is lawful / not an authority change"; C² §26 (`:1104–1110`) and §47.2 (`:1696–1702`) do
  and are not cited. `CANONICAL_CONTRACTS.md`'s "Retries are new attempts" is at §1 (`:30`), not §6.
- **NC-10 (check 9b).** `COORDINATOR_STATE.md:44` still enumerates "four decision-gating owner rulings
  (OD-1…OD-4) plus three refinements" while the frozen design carries nine decisions (`:605–721`),
  including the remediation-added OD-8/OD-9 that the design calls necessary/required.
- **NC-11 (check 9c).** E-10 promises the design's characterisation is corrected to "Tasks 1–19
  implemented, with the ledger table's per-task states as recorded"; §15 (`:841`) omits the
  qualification.
- **NC-12 (check 9d).** The design/state cite `STATE_MAINTENANCE_PROTOCOL.md` as reserving "global
  current-state updates" for an independent reconciliation agent; the protocol's literal text
  (`:36`, `:38–49`) names `01_CURRENT_STATE_AND_HANDOFF.md`. The extension to `COORDINATOR_STATE.md`
  is reasonable but not literal.
- **NC-13 (check 10).** `:847–848`'s enumeration of the only `PASS` strings omits the two other
  quotations (`:798`, `:845`); E-8 (`:799`) says the three formal terms are "used explicitly from §14
  onward" though all occur only in §15 (`:840`, `:841`, `:845`); `COMPLETED` applied to a lane list
  containing two `NOT_CERTIFIED` verdicts (`ledger.md:151`, `:153`) is a mild ambiguity; and
  `HISTORICAL_FAILURE`/`FAILED` is an umbrella characterisation whose authoritative token is
  `GOAL_BLOCKED_TECHNICAL` (quoted in the same row).
- **NC-14 (checks 1, 3).** `parent-verification.md:182` states the full-form render has "**9**"
  read-only entries while listing only four additions to the four-entry base. I re-measured the
  full-form render (`roots.model` null, falsy-filtered at `render-entitlements.py:18`) as
  `6de6d8dc…` with exactly **8** read-only entries. E-1 corrects this only for "C2 claim 6" and does
  not flag the parent memo. All design conclusions use 8; only the parent artifact retains the wrong
  number.
- **NC-15 (checks 1, 2).** The design's own §1 basis citations are otherwise faithful, but the row
  "Controller head now (post-integration)" cannot be independently resolved from the frozen tree —
  see BLOCKER-1. Recorded here so the fix is applied to both surfaces.

---

## 9. `NOT_OBSERVED` register (this lane)

- Workspace verifier output ("exactly the three historical `FAIL` lines + `PASS high-confidence
  secret scan`", design `:62`; ledger `:142`) — **not executed**. Running
  `scripts/verify-workspace.sh` would write into this `REVIEW_ONLY` worktree; not run.
- Python suite figures (`1028 passed, 2 deselected, 0 failed`; v3 falsifier+verdict slice
  `55 passed`) — **not executed**, same reason; reported as coordinator/C2 measurements, not
  independently observed by me. Design `:61`, E-9 `:800`, ledger `:140–141`.
- E-9's "Both are now reproduced in the certification record" — the referenced reproduction lives in
  a certifier memo I am contractually barred from reading; **NOT_OBSERVED by this lane** (not
  disputed).
- Per-lane effective reasoning effort — no per-child override surface exists;
  `NOT_OBSERVED_VIA_RUNTIME_SURFACE` (model verified via `~/.dsh/settings.yaml`).
- The historical (baseline-producing) `host-discovery.json` bytes, its invocation, its run-state
  roots, and the baseline plist bytes — not retained; independently consistent with design §11
  `:740–757` and `parent-verification.md §6`.
- Whether the controller branch's local head `44c33c4b` was ever pushed to
  `origin/controller/gate0/portfolio-v1` — not inspected (out of scope; no network use performed).
- Independent host/operator reproduction of the deterministic re-render proof, `codesign`/`swift
  build` internal network behaviour, and the `kind: a-note` label's origin in E-12 — `NOT_OBSERVED`.

---

## 10. Independent re-measurements performed by this lane

| Measurement | Observed | Matches design |
|---|---|---|
| `codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app \| shasum -a 256` (3×) | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` | ✔ design `:149–151` |
| Renderer output from retained discovery | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1` | ✔ design `:162` |
| Working-tree `.entitlements` file | `3a2c93d0…` (same) | ✔ design `:162` |
| Parsed equality / raw inequality of the two plists | `parsed_equal True`, `raw_equal False` | ✔ design `:164–166` |
| Serialization headers | codesign: single-line, `https://…PropertyList-1.0.dtd`; plistlib: multi-line/tab, `http://` | ✔ design `:183–187` |
| Read-only entry count, build form / full form | 4 / 8 (`roots.model` null) | ✔ design `:127–130`; ✗ `parent-verification.md:182` (NC-14) |
| Renderer input reads | `roots{worktree,worktree_src,python,python_runtime,model,synthetic,ffmpeg,ffprobe}`, `tool_dependency_roots`, `python_dependency_roots`, `output_root`; falsy roots filtered at `:18` | ✔ design `:102–108` |
| `stage-b-build-app.sh:11–12`, `:19` | re-discovery + re-render into `$ENTITLEMENTS`, then `codesign --entitlements "$ENTITLEMENTS"` | ✔ design `:436–441` (G-1) |
| Renderer/discovery/build blobs at `9a76dcd` and HEAD | `77451d26…`, `3ce8c387…`, `09060add…` identical; `9a76dcd` is an ancestor of HEAD | ✔ design `:115–116`, §3 row 3 |
| `c6e5d058` in authority layers | 0 matches in specs/architecture/project/impl-spec/schemas | ✔ design `:140` |
| v2 receipt provenance (`:54–60`, `:75`, `:117`) | codesign extraction wrote `.stage-b-build/StageBSandboxRunner.entitlements`; `:117` = `c6e5d058…` | ✔ design `:156–157`, E-3 |
| `TARGET_SAFETY_RULESET` C07 shape-only binding | `macos_stage_b_target_safety.py:445–447` `_is_digest` only | ✔ design D-2 `:203–208` |
| Network-exception denylist | `macos_stage_b_verdict.py:80–85` = 4 exact keys; `:212–213` membership-only | ✔ design `:430–432` |
| V1 host surface | `verify-stage-b-sandbox.py:438–454` stub; no production caller of `derive_stage_b_v3_verdict`; CLI `:529–541` has no app/bundle arg | ✔ design §6, R9 |
| `COORDINATOR_STATE.md` history | `16 0` insertions/deletions at `958fc4f`; 0 deletions; pre-turn non-empty lines = 41 | ✔ 9(a); ✗ `:59` count |
| Plan rev 1 vs 2–3 baseline rows | rev 1: no row; rev 2–3: two rows incl. the qualifier | ✗ E-5 (NC-2) |
| Baseline commit object | `9a76dcd443156fa663c80b4b412ac8f4fea02da1` resolves as a commit | ✗ E-6 (NC-2) |

No security predicate, entitlement, signing identity, model, provider, protected media, or
destructive git operation was touched. `CHANGED_PATHS` for this lane: this memo only.

---

## 11. Final verdict

**`NOT_CERTIFIED`**

Rationale: the design's substantive authority findings are strong and independently reproduced — the
artifact-identity finding (`c6e5d058…` is the signed bundle's codesign-extracted inventory, not a
renderer output), the retention root cause, the non-weakening V1/V2 framing, the OD-1 deferral, the
OD-9 necessity argument, the M1 precedent, and the complete absence of any Stage-B `PASS`,
`CERTIFIED_CANDIDATE_SHA`, or Gate-0 promotion all check out from primary evidence. However, the
required check **9(b) "no new false claim"** fails on the frozen state surface introduced by this
remediation: `COORDINATOR_STATE.md:58` asserts the post-remediation freeze SHA is recorded in the run
ledger when it is recorded nowhere in the certified artifact set, design §1's controller-head row
defers to a §14 that contains no SHA, and the remediation record's "current-head" item is closed only
cosmetically — which is precisely the class of defect (a stale/absent current-state claim about the
frozen head, on the surface the owner will read) that this remediation turn existed to eliminate.
Blockers are narrow, mechanical, and fixable without touching any security or authority predicate;
they are nonetheless blockers because they defeat the SHA-anchored provenance accounting the design
depends on and misstate what owner approval requires.

**BLOCKERS: 1** (BLOCKER-1). **NON-BLOCKING COMMENTS: 15** (NC-1…NC-15). **`NOT_OBSERVED`: 7 items** (§9).

This memo certifies the frozen design at `44c33c4b52e851e2afdbc720aaeccb1170096193` only, and asserts
nothing about runtime behaviour, authorization, or promotion.
