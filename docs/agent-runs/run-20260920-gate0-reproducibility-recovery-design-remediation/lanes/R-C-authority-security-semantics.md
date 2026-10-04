# R-C-authority-security-semantics — independent review lane memo

## 0. Mandatory preflight (recorded VERBATIM, before substantive work)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/R-C-authority-security-semantics
branch=agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-C-authority-security-semantics
base_sha=9c3fea78c3356829a4ac0459b656066c059346e6
head_sha=9c3fea78c3356829a4ac0459b656066c059346e6
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-C-authority-security-semantics.md
```

Observed (every command run with explicit `workdir` = the lane worktree above):

```text
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/R-C-authority-security-semantics
$ git rev-parse HEAD
9c3fea78c3356829a4ac0459b656066c059346e6
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-C-authority-security-semantics
$ git status --porcelain
(empty)
```

- `HEAD == base_sha` ✓. Branch is the assigned lane branch, not `main` ✓. Worktree is the lane
  worktree, not the canonical main worktree ✓. No `BLOCKED` condition.
- Read-only cross-check of the canonical controller worktree (read but never written):
  `git rev-parse HEAD` → `9c3fea78c3356829a4ac0459b656066c059346e6`, branch `controller/gate0/portfolio-v1`.
  No mutating command was run there.

## 1. Model / reasoning

- Assigned executor policy: `deepseek-flash`, reasoning `high` (session default; lane intent `high`).
- Effective: `deepseek-flash` + `high`. No self-escalation; `deepseek-max` not used and not required —
  the work was resolvable at `high`. No `ESCALATION_REQUIRED` condition arose.
- Declared intent and effective value agree.

## 2. Scope, write mode, and prohibitions observed

- Scope: verify MB-6 and MB-7 independently; resolve them **semantically** (8 required determinations);
  produce a term-by-location table, A16-by-path specification, corrected §5.5 bullet, ready-to-apply
  replacement text for OD-3 / §7 Tier 2 / §5.7b / §8 / §15; triage NB-7 and related OD wording defects.
- Write mode REVIEW_ONLY. Only substantive write in this lane: this memo. Nothing else was modified,
  created or deleted; `git status --porcelain` was empty before writing this memo.
- Not done (binding prohibitions): no runtime implementation, no implementation plan, no live Stage-B
  probe, no provider/network request, no model download, no dependency installation, no access to
  protected/archive/scored/held-out media, no entitlement/signing widening, no C² spec revision, no
  frozen-plan revision, no Gate promotion, no destructive Git, no edits outside this memo path.
- I did **not** decide OD-1. All replacement text is written to be correct under either reading and to
  make the conditional semantics explicit.

## 3. Files inspected

| File | Why |
|---|---|
| `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (932 lines, all of §2.4, §4–§10, §11, §13–§15) | the artifact under review |
| `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` §7 `:223–262`, §33 `:1291–1310`, §38 `:1423–1451` | prove the C07 vs C1–C16 numbering distinction |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` and `…-attempt.json` | target-safety-validator check ids `C01…C08` |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md` | MB-6/MB-7/NB-7 parent framing |
| `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC3-security-nonweakening.md` | originating certifier evidence |
| `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:237–245` | owner ruling = literal byte invariance |
| `git show 44c33c4b:…design.md`, `git show 7be6105dd7d89627006805ae371f3178f49a95ec:…design.md` | provenance of A16 / new codes |
| `src/gate0/feasibility/macos_stage_b_verdict.py:71–85`, `:205–213` | four-key denylist |
| `scripts/stage-b-render-entitlements.py:1–27` | hardcoded three-key render dict |
| `scripts/target-safety-validate.py:120–151`, `:185`, `:220` | C07 is validator-layer, caller-supplied inventory |

## 4. Independently measured evidence (commands with observed output)

### E-1 — §5.7b B1, the OD-1(a) conditional framing, and the retention rule

```text
$ sed -n '412,413p;496p;506,509p' docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
- Generation A's baseline digest may appear in generation B **only** in a field explicitly named
  for non-satisfaction, together with the owner-visible delta record.
**Therefore, under OD-1(a), generation B MUST carry a baseline-relative pass condition:**
`OD-1(a)` is the reading the repository evidence supports (the plan's own revisions 2–3 named the
extraction file path, and no `plistlib` output can ever produce that digest). On that reading the
correct action is to **keep** the baseline check, not to supersede it. Superseding it is necessary
only under `OD-1(b)`, and then only as an explicit owner-authorized change.
```

Exact B1 predicate text, `:498–499`:

```text
> **B1.** `sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
> Failure ⇒ `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; the generation is not a pre-live candidate.
```

The conditional framing is therefore unambiguously `OD-1(a) ⇒ MUST carry B1` / `OD-1(b) ⇒ supersession
only by explicit owner-authorized change`. **CONFIRMED.**

### E-2 — OD-3's mechanism text vs its own B1 note

```text
$ sed -n '697p;699p;713,715p;724,726p' <design>
- **Type:** Yes/No, plus a mechanism choice. **Recommend: YES / M1.**
  pre-live envelope, with Step D clause 1 satisfied **for generation B** by generation-local byte
- **M1 (recommended, narrowest):** an **owner ruling** superseding Step D clause 1 for generation B;
  the frozen plan stays byte-identical at `f6b89017…`. Precedent: Owner Ruling B / D4 ("the frozen
  historical implementation plan is not rewritten").
  **Note on B1:** because B1 *retains* the historical baseline as a pass condition under OD-1(a),
  authorizing generation B does **not** relax Step D clause 1 — it applies it. That is the
  security-preferring outcome and the reason OD-1(a) is recommended.
```

`:697` recommends `YES / M1`; `:713` defines M1 as `superseding Step D clause 1`; `:725` says the same
instrument `applies` clause 1. `:699` retains the gen-1 "satisfied by generation-local byte
reproducibility" satisfier. **The contradiction is textual and internal to a single OD block.**

### E-3 — §7 Tier 2 is unconditional

```text
$ sed -n '599p' <design>
| **Tier 2** | Authority amendment re-anchoring Step D clause 1 for generation B (and, only under OD-1 option (b), a narrow C² revision) | none | no | **owner decision** |
```

The parenthetical conditions the **C² revision** on OD-1(b) but leaves the **re-anchoring** itself
unconditional — i.e. Tier 2 demands a re-anchoring even under the recommended OD-1(a), which §5.7b
`:506–509` forbids. **CONFIRMED.**

### E-4 — §8 binds B1 but has no counterpart code for "OD-1(a) selected, B1 not applied"

```text
$ sed -n '631p' <design>
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | C7a / **B1** (§5.7b) | **security failure under OD-1(a)**; the signed bundle's extracted inventory no longer equals `c6e5d058…` |

$ sed -n '620,645p' <design> | grep -o -E '^\| `[^`]+`' | tr -d '|'
`GENERATION_IDENTITY_ALREADY_EXISTS`  `BASELINE_INPUT_EXISTS`  `MANIFEST_INCOMPLETE`
`CAPTURE_DIGEST_MISMATCH`  `OUTPUT_ROOT_SOURCE_CONFLICT`  `RENDER_INPUT_NOT_FROZEN`
`RENDER_DIGEST_MISMATCH`  `SIGNING_ENTITLEMENTS_NOT_FROZEN`  `FROZEN_EVIDENCE_MUTATED_BY_BUILD`
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`  `PROVENANCE_INCOMPLETE`
`ENTITLEMENT_POLICY_INVARIANT_VIOLATION`  `ENTITLEMENT_ALLOWLIST_VIOLATION`  `SIGNING_IDENTITY_DRIFT`
`PINNED_ENTITLEMENT_ROOT_ABSENT`  `TARGET_SAFETY_STATE_NOT_VALIDATED`  `RENDER_NOT_BYTE_REPRODUCIBLE`
`REPRODUCIBILITY_PROOF_VACUOUS`  `GENERATION_IDENTITY_COLLISION`  `EVIDENCE_NOT_RETAINED`
`EVIDENCE_PACKAGE_IS_THE_CANDIDATE`  `C07_NOT_VERIFIER_DERIVED`
`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`
```

None of those 23 codes covers *"the recorded OD-1 reading is (a) but B1 was not applied"*, and none
consumes A16. `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` fires only on a *mismatch*, not on
*non-application*; `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` is explicitly OD-1(b)-only. **CONFIRMED:
no counterpart check exists.**

### E-5 — A16 provenance: introduced by the final, never-certified remediation

```text
$ for s in 44c33c4b 7be6105d; do echo "-- $s"; \
    git show $s:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md \
    | grep -c -E "A16|baseline-identity\.json|BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE|FROZEN_EVIDENCE_MUTATED_BY_BUILD"; done
-- 44c33c4b
0
-- 7be6105d
8
```

A16 (and `baseline-identity.json`, `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`,
`FROZEN_EVIDENCE_MUTATED_BY_BUILD`) are absent at `44c33c4b` and present at `7be6105d` — the final
remediation commit, which is the failed certification subject. **CONFIRMED: A16 was introduced by the
final remediation.** The remediation did not touch §5.5.

### E-6 — C07 vs C1–C16 numbering (proves the OD-3 "v3 predicates" exclusion can be read precisely)

```text
$ python3 -c "import json;d=json.load(open('docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json'));print(sorted(c['check_id'] for c in d['checks']))"
['C01_token_neutrality','C02_literal_shape','C03_class_pin','C04_probe_call_site',
 'C05_renderer_closure','C06_hosts_absence','C07_entitlement_inventory','C08_provenance']

$ grep -n "^## 33\. " docs/superpowers/specs/2026-09-13-…-design.md
1291:## 33. Filesystem v3 typed shape and C16 (frozen architecture decision)
$ sed -n '1451p' docs/superpowers/specs/2026-09-13-…-design.md
11. C16 filesystem deny closure;
```

Spec §7 `:229–245` defines the v3 walk predicates `C1`–`C13`, retired `C14`, `C15`; `C16` is defined
at spec §33 `:1291–1310` and ordered in §38 `:1451`. The target-safety-validator checks are the
**separate** `C01…C08` namespace. So the design's `C07_entitlement_inventory` (§6 `:549`, OD-3 `:727–734`,
OD-4, §8 `:643`) is validator-layer, and OD-3's `C1–C16` exclusion does not reach it. **The OD-3
scope clarification at `:727–734` is correct and load-bearing; it is not the defect.** The defect is
that the same block's *mechanism* text (`:713`) contradicts §5.7b.

### E-7 — NB-7: the allowlist is key-only, value-unconstrained, and has no Tier-0 implementation

```text
$ python3 - <<'PY'  (extract DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS from macos_stage_b_verdict.py)
denylist keys: ['com.apple.security.network.client','com.apple.security.network.server',
 'com.apple.security.temporary-exception.network.client',
 'com.apple.security.temporary-exception.network.server']
$ sed -n '20p' scripts/stage-b-render-entitlements.py
    return {"com.apple.security.app-sandbox":True,"com.apple.security.temporary-exception.files.absolute-path.read-only":sorted(set(x+"/" for x in read)),"com.apple.security.temporary-exception.files.absolute-path.read-write":[write+"/"]}
```

- §5.6 `:422–428` constrains **keys** ("array of absolute paths"); it imposes no value-level bound on
  the array members or their count.
- §7 Tier 1 `:598` states outright that `ENTITLEMENT_ALLOWLIST_VIOLATION` logic "currently has no
  implementation and is assigned to no tier at Tier 0", yet §8 `:634` presents the row as a live
  `**security failure**` with no "not fireable at Tier 0" caveat, and §6 `:577–578` asserts generation
  B's entitlement evidence is "protected by C7a, C9 and the allowlist (§5.6–§5.7)". Under §7's own
  statement, the allowlist half of that protection does not exist at Tier 0. **NB-7 is CONFIRMED and
  is materially stronger than the parent's framing** (see §9 below).

## 5. MB-6 verdict

**Verdict: CONFIRMED.**

The recommended grant instrument (OD-3, mechanism M1) authorizes superseding the only
baseline-relative anti-widening predicate that §5.7b requires be retained, and the design's own
recommended pair is internally contradictory:

- `:697` `**Recommend: YES / M1.**`
- `:698–701` clause 1 "satisfied **for generation B** by generation-local byte reproducibility" — the
  gen-1 `(b)`-shaped satisfier, still present verbatim.
- `:713–715` `**M1 …** an **owner ruling** superseding Step D clause 1 for generation B`.
- `:496` `under OD-1(a), generation B MUST carry a baseline-relative pass condition` (B1).
- `:506–509` `the correct action is to **keep** the baseline check, not to supersede it. Superseding
  it is necessary only under OD-1(b)`.
- `:724–726` `authorizing generation B does **not** relax Step D clause 1 — it applies it`.
- `:599` Tier 2 unconditionally demands an "Authority amendment re-anchoring Step D clause 1 for
  generation B".
- `:631` + E-4: `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` is bound to `C7a / B1 (§5.7b)`, and **no**
  §8 code detects "OD-1(a) selected while B1 is not applied".

Materiality is established by the design's own words at `:501–504`: B1 is the **only** detector of
baseline-relative read-path widening ("a new generation could be perfectly reproducible from its own
frozen inputs while granting strictly broader read scope"). An operator taking the recommended pair
literally, with M1 read as a supersession, can produce a widened-but-locally-reproducible generation B
and describe it as non-widened, with no code firing. This is generation-2 blocker R3-B2 only partially
remediated.

## 6. MB-7 verdict

**Verdict: CONFIRMED.**

The newly added load-bearing A16 contradicts §5.5's generation-separation rule, so there is no
admissible content specification for the artifact that carries the retention/supersession evidence
for the sole baseline-relative predicate:

- `:412–413` (§5.5, headed "**machine-enforced**") — `Generation A's baseline digest may appear in
  generation B **only** in a field explicitly named for non-satisfaction, together with the
  owner-visible delta record.`
- `:360` (A12) — the only field the design actually *names* for non-satisfaction.
- `:364` (A16) — `**load-bearing** record of generation A's verbatim baseline digest, the OD-1
  reading applied, and — under OD-1(a) — the **B1 pass-condition result**` → under OD-1(a) this is a
  **satisfaction** record, not a non-satisfaction field.
- `:514` — `the superseded-baseline record must live in a **load-bearing** artifact, not in the
  `generation.json` that §5.5 declares non-load-bearing; A16 is added for that purpose.`
- `:644` (§8, V2 row) — `its record must live in the load-bearing A16`.

An implementer must either omit the record (violating §5.3/§5.7b/§8) or create it (violating §5.5).
Both normative sections cannot be satisfied simultaneously. **CONFIRMED.**

**Additional defect found by this lane (FC3 N-5, independently reproduced):** A16's "load-bearing"
status has no consuming predicate. `grep -n "A16" <design>` returns only `:364`, `:514`, `:644`, `:712`
— three assertions plus one requirement, and **no** failure code, step binding, or `MANIFEST.sha256`
membership rule consumes A16. §5.5 `:414–415` says binding is enforced "by the §27-rule-4 bindings",
but no §27-rule-4 binding over A16 is enumerated. This is why determination 8 below adds both a
normative fail-closed rule and a code that consumes A16 — closing FC3 N-5 without new architecture.

## 7. Semantic resolution of MB-6 and MB-7 (8 required determinations)

The rule set below is written to be **valid under either OD-1 reading**, and to be unambiguous when
the owner picks one. It changes no `C1–C16`, `C13`, `C15`, `C12`, precedence, terminal sweep, shared
contract, spec, plan, ledger, runtime code or test.

### D-1 — Step D clause 1 is retained under OD-1(a)

**Rule.** Under OD-1(a), Step D clause 1 is **retained and applied** in generation B as B1. Only
OD-1(b), by an explicit owner authorization naming the superseded value, the replacement value and the
owner-visible delta, may supersede or re-anchor it. No grant instrument in this design — including
OD-3/M1 and M2 — may be read as authorizing removal of clause 1 under OD-1(a).

Location: §5.7b, inserted immediately after the B1 blockquote (`:499`).

Normative sentence (ready to apply):

```markdown
**Retention rule (normative).** Under **OD-1(a)** Step D clause 1 is **retained and applied** in
generation B as **B1** below. No instrument in this design authorizes superseding, re-anchoring,
replacing or relaxing it on that reading — including an OD-3/M1 grant read on its own. Explicit
supersession or re-anchoring of Step D clause 1 is permitted **only** under **OD-1(b)**, **only** by an
owner authorization that names the superseded value, the replacement value and the owner-visible
delta, and **only** with the V2 guard (§8) and the A16 supersession record (§5.3, §8).
```

### D-2 — B1 is the authoritative baseline-relative anti-widening predicate

**Rule.** B1 is the authoritative baseline-relative anti-widening predicate for generation B under
OD-1(a). Stated explicitly:

| Property | Value |
|---|---|
| Exact predicate | `sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`, where A3 is the `codesign -d --entitlements :-` extraction of the signed bundle (design `:498`, `:351`) |
| Failure code | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` (§8 `:631`) |
| Binding stage | **C7a's post-sign half** — §5.7's "After signing" assertion (`:481–483`). Note for precision: §5.2's C7a row (`:331`) describes only the **pre-sign** condition, while §8 `:631` binds a post-sign code to C7a. The design should say C7a has a pre-sign half (`SIGNING_ENTITLEMENTS_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`) and a post-sign half (B1 / `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`), both before C9/C10 |
| Record home | A16 `baseline-identity.json`, load-bearing (§5.3 `:364`) |
| Relationship to generation-local byte reproducibility | **strictly stronger.** C6/C7/C10 prove `bytes(render) == A2` from retained frozen inputs; that is satisfiable by a widened-but-deterministic policy (design `:501–504`). B1 additionally pins the **absolute** baseline identity. Generation-local reproducibility is a **necessary but strictly weaker** condition and MUST NOT be recorded, described or accepted as the Step D clause 1 satisfier under OD-1(a) |

Normative sentence (ready to apply, §5.7b after the B1 blockquote):

```markdown
**B1 is the authoritative baseline-relative anti-widening predicate for generation B under OD-1(a).**
It is evaluated on the post-sign `codesign` extraction and is bound at C7a (§5.7, §8). Generation-local
byte reproducibility (§5.4; `RENDER_NOT_BYTE_REPRODUCIBLE`, C10) is a **necessary but strictly weaker**
condition: it is satisfiable by a widened-but-deterministic entitlement policy and therefore MUST NOT be
recorded, described or accepted as satisfying Step D clause 1 in place of B1.
```

### D-3 — What M1 actually authorizes (and M2's re-characterisation)

**Rule.** M1 authorizes **generation B** — a new, distinctly identified pre-live generation — **not** a
supersession of Step D clause 1. Under OD-1(a) M1 **retains and applies** clause 1 by requiring B1.
Only under OD-1(b) does M1 carry an explicit, owner-recorded supersession.

Ready-to-apply M1/M2 replacement text (§10 OD-3, replacing `:713–716`):

```markdown
- **M1 (recommended, narrowest):** an **owner ruling** that authorizes a new, distinctly identified
  pre-live **generation B** under Task 20's pre-live envelope. **M1 does not supersede, re-anchor,
  replace or relax Step D clause 1.** Under the recommended **OD-1(a)** M1 **retains and applies**
  clause 1 by requiring generation B to carry and satisfy the baseline-relative pass condition **B1**
  (§5.7b). Only under **OD-1(b)** does M1 authorize the explicit supersession of clause 1 for
  generation B, and then only with the superseded value, the replacement value, the owner-visible
  delta, the A16 supersession record and the V2 guard. The frozen plan stays byte-identical at
  `f6b89017…`. Precedent: Owner Ruling B / D4 ("the frozen historical implementation plan is not
  rewritten").
- **M2:** issue plan **revision 10** recording the same generation-B authorization, preserving
  revision 9 in Git history. Under **OD-1(a)** revision 10 changes **no** predicate: it records the
  **retained** clause 1 together with B1. Only under **OD-1(b)** does revision 10 carry the re-anchored
  clause-1 predicate (and, where the cross-environment reading of §28 applies, the narrow C² revision 7
  of the §10 spec-layer question).
```

**Are M1 and M2 still the right mechanism options?** Yes — the two mechanism classes (owner ruling
with the frozen plan untouched; plan revision 10) remain correct and sufficient. What was wrong was
their **characterisation**, not their existence. Two caveats the design must state: (a) under
OD-1(a), M1 alone is sufficient and M2 is optional; (b) under OD-1(b) M1 alone is **not** sufficient
if the owner adopts the cross-environment reading of §28, because §10's spec-layer question
(`:800–812`) then requires a narrow C² revision (revision 7) that no plan revision can supply.

### D-4 — Correct term by location

| # | Location | Current wording | Correct term | Reason |
|---|---|---|---|---|
| 1 | §10 OD-3 `:697` | `**Recommend: YES / M1.**` | `**Recommend: YES / M1 — on the OD-1(a) reading, where M1 authorizes generation B and retains clause 1 as B1.**` | The instrument must not be presented as clause-1 removal while the design's recommended reading retains it |
| 2 | §10 OD-3 `:698–701` | clause 1 "satisfied … by generation-local byte reproducibility" | clause 1 **retained and applied as B1**; generation-local byte reproducibility **also required, strictly subordinate to B1** | Local reproducibility is strictly weaker (D-2) and cannot be the clause-1 satisfier under OD-1(a) |
| 3 | §10 OD-3 `:708–712` | "remains a **satisfied anti-widening predicate**"; "Only under OD-1(b) is the baseline **superseded**" | **retain/apply** (OD-1(a)); **supersede** (OD-1(b), explicit only) | Already correct — keep unchanged |
| 4 | §10 OD-3 `:713–715` (M1) | "owner ruling **superseding** Step D clause 1" | **authorize generation B**; **retain/apply** B1; **supersede** only on OD-1(b) | See D-3 |
| 5 | §10 OD-3 `:716` (M2) | "with the same **replacement**" | **issue revision 10 recording the generation-B authorization and the retained clause 1 + B1**; re-anchor only on OD-1(b) | M2 inherited M1's defective wording verbatim |
| 6 | §10 OD-3 `:717–723` ("Does not authorize") | silent on clause 1 | add: **does not authorize superseding/re-anchoring Step D clause 1, nor using generation-local byte reproducibility as a substitute for B1, unless OD-1(b) is selected** | The exclusion list is the natural place to make the unsafe combination unauthorized by construction |
| 7 | §10 OD-3 `:724–726` ("Note on B1") | "does **not** relax … it **applies** it" | **apply** | Already correct — keep, and append the D-8 fail-closed sentence |
| 8 | §7 Tier 2 `:599` | "Authority amendment **re-anchoring** Step D clause 1 for generation B" (unconditional) | **conditional: only under OD-1(b)**; under OD-1(a) Tier 2 is **not required** — clause 1 is **retained/applied** as B1 | Unconditional re-anchoring contradicts §5.7b `:506–509` |
| 9 | §5.7b `:489` heading | "normative under OD-1(a)" | keep; add the **retention rule** and **authoritative-predicate** sentences | Makes retention normative rather than incidental |
| 10 | §5.7b `:506–509` | "**keep** the baseline check, not **supersede** it" | **retain/apply** / **supersede** | Correct as written — keep |
| 11 | §5.7b `:513` | "the **superseded**-baseline record" | "the **baseline-identity** record (a **satisfaction** record under OD-1(a); a **supersession** record under OD-1(b))" | Under OD-1(a) nothing is superseded; the noun forces the OD-1(b) path |
| 12 | §4 generation-B flow `:286–289` | (silent) | insert an explicit step: **applies the retained baseline-relative pass condition B1 (OD-1(a)) — or, only under OD-1(b), records the owner-authorized supersession** | The generation-B shape must show clause 1's disposition; it currently omits it entirely |
| 13 | §6 `:559–561` (V2) | "byte-invariance against a codesign extraction, with the historical value retained and still checked" | B1 supplies the byte-invariance under OD-1(a); **V2 is the supersession-record guard on the OD-1(b) path** | As written V2 appears to be the byte-invariance mechanism, duplicating/replacing B1 |
| 14 | §8 `:631` | "**security failure under OD-1(a)**" | keep; make the reading-conditionality explicit ("applies whenever the recorded OD-1 reading is (a); under OD-1(b) the §8 V2 row applies instead") | Removes the ambiguity that lets a reader think the row is reading-independent |
| 15 | §8 `:644` (V2) | "where **B1 is replaced by this guard**" | "where **B1 is superseded by explicit owner authorization** and this guard verifies the supersession record" | "Replaced" implies automatic substitution with no owner act |
| 16 | §15 `:912`, `:916–923` | no clause-1 disposition vocabulary; `BLOCKED` row covers generation A only | add **`RETAINED_APPLIED`** and **`SUPERSEDED_BY_OWNER_AUTHORIZATION`** rows; condition the status line on OD-1 | Standing must show that generation B's disposition is reading-dependent |

### D-5 — What A16 records under OD-1(a) (satisfaction/binding record)

A16 is a **load-bearing** record. Under `od_1_reading = "a"` it records:

| Field | Content |
|---|---|
| `schema_version`, `generation_b_run_id` | canonical JSON envelope |
| `od_1_reading` | `"a"` |
| `step_d_clause_1_disposition` | `"RETAINED_APPLIED_AS_B1"` |
| `generation_a_baseline_entitlement_digest` | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` (generation A's verbatim value, unmodified) |
| `b1_predicate` | the literal comparison `sha256(A3) == c6e5d058…` |
| `b1_predicate_subject` | the A3 object identity (the `codesign -d --entitlements :-` extraction of the signed bundle whose `app_digest` the package binds) |
| `b1_binding_stage` | `"C7a"` (post-sign extraction verification, §5.7) |
| `b1_result` | `"SATISFIED"` |
| `b1_observed_digest` | `sha256(A3)` as measured |
| `b1_evidence_ref` | the A3 / A13 / A14 digests that bind the measurement |
| `supersession` | absent (must be **absent**, not null-with-delta) |
| `owner_visible_delta` | `"NONE — no supersession under OD-1(a)"` |
| `load_bearing` | `true` |
| `a17_anchor_ref` | the pre-build anchor record that fixes A16's own digest (§5.7) |

### D-6 — What A16 records under OD-1(b) (supersession / non-satisfaction / delta record)

Under `od_1_reading = "b"` A16 records:

| Field | Content |
|---|---|
| `od_1_reading` | `"b"` |
| `step_d_clause_1_disposition` | `"SUPERSEDED_BY_OWNER_AUTHORIZATION"` |
| `owner_authorization_ref` | the exact owner ruling / revision identifier that authorizes the supersession (no bare assertion) |
| `superseded_value` | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| `replacement_value` | the new measured A3 digest |
| `historical_value_retained` | `true` (V2 verifies this) |
| `owner_visible_delta` | the byte / key-set / value delta between the baseline and the replacement, together with its measured cause — **mandatory**, not optional |
| `b1_predicate` | `null` (not applied) |
| `b1_result` | `"NOT_APPLICABLE_SUPERSEDED"` |
| `v2_guard` | `"BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA"` — armed; fires if `historical_value_retained` is false or the delta is absent |
| `load_bearing` | `true` |

Both paths keep A16 **load-bearing**: the OD-1(a) content is a *satisfaction/binding* record, the
OD-1(b) content is a *supersession/non-satisfaction/delta* record. Both are admissible; nothing in
§5.5 may forbid either.

### D-7 — Corrected §5.5 bullet 3 (generation separation on both paths)

Replace §5.5 bullets 3 (`:412–413`) with the following **single** bullet (bullets 1, 2, 4 unchanged):

```markdown
- Generation A's baseline digest may appear in generation B in **exactly two** modes, and nowhere else:
  1. **in the load-bearing A16 `baseline-identity.json`** — the designated home for the
     retention/supersession evidence **on both paths**: under **OD-1(a)** it records the **applied B1
     pass-condition result** (a **satisfaction/binding** record); under **OD-1(b)** it records the
     owner-authorized **supersession** together with the owner-visible delta (a **non-satisfaction**
     record); and
  2. **in a field explicitly named for non-satisfaction** (`generation.json`'s declared
     non-load-bearing baseline field; A12), which must additionally carry the owner-visible delta
     record.
  Every **other** occurrence of generation A's baseline digest in generation B — including any
  load-bearing field other than A16, and any occurrence without the delta record — is inadmissible.
  Because A16 is load-bearing, its content is bound by the §27-rule-4 bindings, and its recorded
  `od_1_reading` must agree with the disposition and result it carries (see the §5.7b fail-closed
  rule and `BASELINE_ANCHOR_NOT_APPLIED`).
```

This preserves the "named for non-satisfaction" discipline for every occurrence that is **not** A16
(`generation.json`, A12) while making the load-bearing A16 admissible on both paths. It does not
touch §27 rule 4 itself; it restates the existing binding claim at `:414–415` and adds only the
required consistency obligation.

### D-8 — Making `OD-1(a) + OD-3/M1` unable to discard B1 (fail closed)

Two additions, both documentation-level. No runtime code; no change to `C1–C16`, `C13`, `C15`, `C12`,
precedence, the terminal sweep, or shared contracts. The new code is bound to the design's own
existing C7a/target-safety-binding layer, exactly where `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`
and V2 already live.

**(a) Normative sentence (ready to apply, §5.7b after the retention rule):**

```markdown
**Fail-closed rule (normative).** The recorded `od_1_reading` in A16 governs which condition generation
B must satisfy:

- `od_1_reading = "a"` ⇒ generation B MUST carry `b1_result = "SATISFIED"` with the measured A3 digest
  equal to `c6e5d058…`. Any other state — an absent A16, an unrecorded reading, a reading of `"a"`
  with no applied B1, or a reading of `"a"` whose only clause-1 evidence is generation-local byte
  reproducibility — is `BASELINE_ANCHOR_NOT_APPLIED` and **fails closed**.
- `od_1_reading = "b"` ⇒ generation B MUST carry a complete supersession record
  (`owner_authorization_ref`, `superseded_value`, `replacement_value`, `owner_visible_delta`) and is
  guarded by V2 (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`).

**An OD-3/M1 grant, read on its own, does not authorize discarding B1.** Generation-local byte
reproducibility is never an admissible satisfier for Step D clause 1 under OD-1(a).
```

**(b) New §8 row (ready to apply, inserted after `:631`):**

```markdown
| `BASELINE_ANCHOR_NOT_APPLIED` | C7a (post-sign; record A16) | **security failure under OD-1(a)**; stop. The recorded `od_1_reading` is `(a)` but B1 was not applied — A16 is absent, carries no B1 result, or records generation-local byte reproducibility as the clause-1 satisfier. Fail closed rather than accept a locally-reproducible-but-baseline-unchecked generation |
```

Effect: the new code is bound to an existing step (C7a), so §5.2's "every code is bound to a step and
every step has at least one code" invariant (`:340–341`) holds; and A16 is now consumed by a
fail-closed predicate, closing FC3 N-5. Nothing is added to the v3 walk, so OD-3's `C1–C16` exclusion
still does not reach it (consistent with §6 `:564–569` and OD-3 `:727–734`).

## 8. Ready-to-apply replacement text (consolidated, by location)

### R-1 — §5.3 A16 row (`:364`), replace

```markdown
| A16 | `baseline-identity.json` | **load-bearing** baseline-identity record. Under the recorded **OD-1(a)** it carries: generation A's verbatim baseline digest; the reading applied; the **B1 pass-condition result** with its predicate, subject, binding stage (C7a), observed digest and binding evidence. Under the recorded **OD-1(b)** it carries the owner-authorized **supersession** record: the owner-authorization reference, the superseded value, the replacement value and the owner-visible delta. It is bound by the §27-rule-4 bindings and consumed by `BASELINE_ANCHOR_NOT_APPLIED`. This is deliberately **not** `generation.json`, which §5.5 declares non-load-bearing |
```

### R-2 — §5.7b, append after `:514`

Apply D-1 (retention rule), D-2 (authoritative-predicate sentence) and D-8(a) (fail-closed rule), and
change `:513`'s "the superseded-baseline record" to "the baseline-identity record".

### R-3 — §7 Tier 2 row (`:599`), replace

```markdown
| **Tier 2** | Authority amendment **only if OD-1(b) is selected**: re-anchoring Step D clause 1 for generation B (and, where the cross-environment reading of §28 applies, the narrow C² revision 7). Under the recommended **OD-1(a)** Tier 2 is **not required**: clause 1 is **retained and applied** as B1, and no authority amendment is made | none | no | **owner decision (OD-1)** |
```

Also in the same table, Tier 0 (`:597`) and §5.7c `:529` must read `A1–A17` (not `A1–A15`).

### R-4 — §8 rows (`:631`, insert after it, `:644`), replace/insert

```markdown
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | C7a / **B1** (§5.7b) | **security failure** whenever the recorded OD-1 reading is **(a)**; the signed bundle's extracted inventory (A3) no longer equals `c6e5d058…`. Under OD-1(b) this row does not fire and the V2 row below applies instead |
| `BASELINE_ANCHOR_NOT_APPLIED` | C7a (post-sign; record A16) | **security failure under OD-1(a)**; stop. The recorded `od_1_reading` is `(a)` but B1 was not applied — A16 is absent, carries no B1 result, or records generation-local byte reproducibility as the clause-1 satisfier. Fail closed |
```

and

```markdown
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | **V2** — declared but not step-bound at Tier 0; applies **only** on the OD-1(b) path, where B1 is **superseded by explicit owner authorization** and this guard verifies the supersession record in the load-bearing A16 | stop; the historical value was silently dropped |
```

### R-5 — §10 OD-3 (`:695–734`), replace the mechanism and question clauses

- `:697` → `- **Type:** Yes/No, plus a mechanism choice. **Recommend: YES / M1 — on the OD-1(a) reading, where M1 authorizes generation B and retains Step D clause 1 as B1.**`
- `:698–701` → replace the satisfier clause with:
  `pre-live envelope, with Step D clause 1 **retained and applied** for generation B under the recommended **OD-1(a)** as the baseline-relative pass condition **B1** (§5.7b). Generation-local byte reproducibility is **also required** — the render input set is captured, tracked and digest-bound before the asserted render (§5.2 C2–C4) and the §5.4 procedure proves the render from those retained bytes — but it is **strictly subordinate** to B1 and is not the clause-1 satisfier:`
- `:713` → replace `superseding Step D clause 1 for generation B` with `authorizing a new, distinctly identified pre-live generation B … **M1 does not supersede, re-anchor, replace or relax Step D clause 1.** Under **OD-1(a)** M1 **retains and applies** clause 1 by requiring **B1**; only under **OD-1(b)** does M1 authorize the explicit, owner-recorded supersession, with the superseded value, replacement value, owner-visible delta, A16 record and V2 guard.` (full text at D-3)
- `:716` → M2 text at D-3.
- `:717–723` → insert into "**Does not authorize:**" the clause: `superseding, re-anchoring, replacing or relaxing **Step D clause 1** for generation B, or using generation-local byte reproducibility as a substitute for B1, **unless OD-1(b) is selected** (in which case the supersession must be explicit, owner-recorded in A16, guarded by V2, and accompanied by the owner-visible delta);`
- `:724–726` → keep, and append: `Under OD-1(a) an M1 grant is therefore **not** permission to discard B1: a generation that fails to apply B1 is `BASELINE_ANCHOR_NOT_APPLIED` and fails closed (§5.7b, §8).`
- Add to the OD-3 note: `Under **OD-1(b)** M1 alone is sufficient only if §28 is read as a mode/unchanged-renderer invariance property; if the owner adopts the cross-environment reading, M1 must be paired with the narrow C² revision 7 (§10, the one spec-layer question).`

### R-6 — §15 (`:910–923`), replace/insert

Status line `:912` →

```markdown
**Design status:** `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL` — with one open,
security-relevant condition: generation B's **Step D clause 1 disposition is reading-dependent**
(OD-1(a) ⇒ **retained and applied** as B1; OD-1(b) ⇒ owner-authorized **supersession** recorded in A16
with the V2 guard). No design text makes clause 1 removal the default under either reading.
```

Insert two rows into the vocabulary table (`:916–923`):

```markdown
| `RETAINED_APPLIED` | Generation B's Step D clause 1 under **OD-1(a)**: the baseline predicate `c6e5d058…` is carried and **satisfied** by **B1** (§5.7b), recorded in the load-bearing A16; not superseded, not re-anchored |
| `SUPERSEDED_BY_OWNER_AUTHORIZATION` | Generation B's Step D clause 1 under **OD-1(b)**: the baseline predicate may be replaced **only** by an explicit owner authorization recorded in A16 with the owner-visible delta and the V2 guard — never by silence, by generation-local byte reproducibility, or by an OD-3/M1 grant read alone |
```

Amend the `BLOCKED` row `:922` to distinguish the generations:

```markdown
| `BLOCKED` | **Generation A:** Step D under the owner's literal byte-invariance ruling as the ledger scoped it; the historical render-input reconstruction. **Generation B:** nothing is `BLOCKED` by this design; its clause-1 disposition is conditional on OD-1 (see `RETAINED_APPLIED` / `SUPERSEDED_BY_OWNER_AUTHORIZATION`) and it remains `NOT_EXECUTED` |
```

Also amend §4's generation-B flow (between `:287` and `:289`) to insert:

```text
  applies the retained baseline-relative pass condition B1 (OD-1(a))
    — or, only under OD-1(b), records the owner-authorized supersession in A16
```

## 9. NB-7 triage (and the related OD wording defects)

### NB-7a — §8 `ENTITLEMENT_ALLOWLIST_VIOLATION` row lacks the Tier-0 "not fireable" caveat

**CONFIRMED. Recommendation: `FIX_NOW`.**

Observed: §7 Tier 1 `:598` states the logic "currently has no implementation and is assigned to no tier
at Tier 0". §5.6 `:439–444` describes allowlist closure as the operative rule. So the §8 `:634` row is
a *declared* code presented as a live `**security failure**` with no caveat, while the V1/V2 rows
(`:643–644`) do carry "declared but not step-bound and not fireable at Tier 0".

**This is stronger than the parent's framing.** §6 `:577–578` asserts that — until V1 lands —
generation B's entitlement evidence "is protected by C7a, C9 and the allowlist (§5.6–§5.7) only". By
the design's own §7 Tier-1 statement, the allowlist component of that protection **does not exist at
Tier 0**, and C9's implemented rule is membership of a **four-key denylist**
(`macos_stage_b_verdict.py:77–84`, `:212–213`; observed in E-7), not allowlist closure. §5.2's C9 row
(`:333`) likewise declares `ENTITLEMENT_ALLOWLIST_VIOLATION` as a fail-closed condition it cannot
deliver at Tier 0. The §6 sentence is therefore a false statement of generation B's Tier-0 protection
and should be corrected in the same edit (say: "protected at Tier 0 by C7a and C9's denylist check;
the §5.6 allowlist is declared but **not fireable at Tier 0** — Tier 1").

### NB-7b — §5.6 constrains keys but not values

**CONFIRMED. Recommendation: `DISCLOSE_ONLY`** (a one-sentence disclosure in §5.6; **do not** add a
value-level predicate).

Rationale: §5.6 `:424–428` admits "array of absolute paths" with no bound on member count or member
identity. The frozen renderer's own `FORBIDDEN`/`exact()` guard
(`scripts/stage-b-render-entitlements.py:6–11`, observed in E-7) does bound the *rendered* roots, and
under OD-1(a) **B1** already detects baseline-relative value-level breadth (4→8 entries is exactly
B1's motivating example, design `:502`). Adding a second value-level rule would duplicate B1 and
constitute new architecture, contrary to the instruction not to add architecture to make a comment
disappear. Under OD-1(b) the gap is real but is precisely the owner-authorized weakening V2 is
designed to disclose. So a disclosure sentence is the right closure: §5.6 should record that key-set
closure is complemented at Tier 0 by C9's denylist only, that value-level breadth is detected **only**
by B1 under OD-1(a), and that no value-level predicate is declared here.

### Related OD wording defects (triage scope)

| # | Defect | Recommendation |
|---|---|---|
| OD-W1 | **OD-4 `:779–783` presupposes an undecided OD.** It recommends "the **codesign extraction of the signed bundle** (consistent with OD-1(a))" while OD-1 is explicitly open; it is presented as a standalone clarifying A/B though its recommendation is only coherent under OD-1(a). | `FIX_NOW` — add: "This recommendation is **conditional on OD-1(a)**. If the owner selects OD-1(b), the governing object re-anchors to the renderer output and this recommendation must be re-read accordingly." |
| OD-W2 | **OD-8 `:738–739` still reads as merely conditional** ("Recommend: YES, and it becomes **necessary only if** …") while its own Framing correction `:753–759` says "OD-8 is therefore a **required** decision, not merely a protective one". The block contradicts itself. | `FIX_NOW` — rewrite the Type/Recommend line to: "**Recommend: YES.** This is a **required** decision, not merely conditional: §7's Tier-1 V1 work needs a production caller for the v3 walk, which OD-8's 'no change to the v3 walk' clause could otherwise be read to exclude. It is **necessary now**, not only under a broad reading of OD-3." |
| OD-W3 | **OD-3's question clause survives from certification generation 1** (`:698–701` "satisfied … by generation-local byte reproducibility") although its own B1 paragraph (`:708–712`) supersedes that framing. | Handled as MB-6 / R-5 (D-1, D-3). |
| OD-W4 | **OD-1 `:681` "Does not authorize" is reading-symmetric but the OD's own *effect* is asymmetric** — it never states which clause-1 disposition follows from each branch. | `FIX_NOW` (small) — add: "**Consequence for Step D clause 1:** (a) ⇒ clause 1 is **retained and applied** as B1 (§5.7b); (b) ⇒ clause 1 is **superseded** only by the separate, explicit owner authorization in OD-3/M1–M2, recorded in A16 with the V2 guard." |
| OD-W5 | **OD numbering is out of order after insertion** — the section runs OD-1, OD-2, OD-3, **OD-8, OD-9, OD-4, OD-5, OD-6, OD-7** (`:668–799`), while §10's purpose is decisions that are "exact, minimal, non-bundled". A reader can miss that OD-8 is required (OD-W2). | `DISCLOSE_ONLY` / low-cost `FIX_NOW` — **reorder the headings into ascending numeric order without renumbering** (no reference churn: the design cites OD ids, not line numbers). Record the ordering as an artefact of insertion, not a dependency order. |
| OD-W6 | **Stale artifact-range claims.** §5.7c `:529` "the A1–A15 evidence set" and §7 Tier 0 `:597` "A1–A15 artifacts" are stale: A16 and A17 exist (`:364–365`). | `FIX_NOW` (trivial) — `A1–A17`. |
| OD-W7 | **§6 `:559–561` V2 definition mis-describes V2's role**, presenting it as the byte-invariance mechanism ("byte-invariance against a codesign extraction, with the historical value retained and still checked") when §5.7b `:511–512` says V2 is only the disclosure guard on the OD-1(b) path and B1 is the byte-invariance mechanism under OD-1(a). | `FIX_NOW` — see term table row 13. |
| OD-W8 | **§8 `:644` V2 row's "declared but not step-bound" caveat is good, but the code has no Tier assignment** while §7 Tier 1 `:598` assigns only the allowlist and V1's host surface. V2's tier is unspecified. | `DISCLOSE_ONLY` — state V2's tier alongside V1's in §7 (both are OD-8-scoped, target-safety-validator-layer work). |

Nothing in this section adds architecture; each item is a wording, conditionality, or disclosure fix.

## 10. Evidence that CONTRADICTS the expected grouping (MB-6/7 = owner-decision/baseline semantic consistency)

1. **The two blockers are not the same defect class, and MB-7 is not a "semantic consistency" defect
   at all.** MB-6 is a genuine authority-semantics contradiction inside OD-3. MB-7 is a *new
   contradiction introduced by the final remediation* (E-5: A16 count 0 at `44c33c4b`, 8 at
   `7be6105d`) between two sections that were each individually correct before it. Treating MB-7 as
   "the same consistency issue" risks a wording-only patch that leaves §5.5 untouched; the §5.5 bullet
   must actually be rewritten (D-7), not annotated.
2. **A16 has no consuming predicate** (FC3 N-5, reproduced: only `:364`, `:514`, `:644`, `:712`
   mention it). A grouping that treats MB-7 as purely a §5.5 wording conflict will not notice that
   even a perfectly-worded A16 could be omitted with nothing firing. D-8(b) is required for that —
   it is a *different* fix from the §5.5 rewrite.
3. **The design's OD-3 scope clarification is NOT part of the blocker** (E-6). `C07_entitlement_inventory`
   is a target-safety-validator check (`C01…C08` namespace), and `C1–C16` is the v3 walk
   (spec §7 `:229–245` + §33 `:1291` + §38 `:1451`). Reading the blocker as "OD-3's exclusion wrongly
   covers V1/V2" would mis-target the fix; the defect is the *mechanism* text at `:713`.
4. **NB-7 is materially adjacent to MB-6, not orthogonal to it.** §6 `:577–578` claims generation B is
   protected by "C7a, C9 and the allowlist", but §7 `:598` says the allowlist has no implementation at
   Tier 0. That is the same failure shape as MB-6 — a protective claim whose enabling instrument is
   absent — so NB-7 should be remediated in the same pass rather than parked.
5. **The parent's listing of `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` as "bound to C7a / B1" is
   accurate but incomplete:** §5.2's C7a row describes only the **pre-sign** condition, so B1's
   binding stage is not actually specified in §5.2 even though §8 binds it there. A fix that only
   touches §8 would leave the step/`code` correspondence (`:340–341`) imprecise.
6. **No evidence was found contradicting MB-6 or MB-7 themselves**; every cited line reproduced
   exactly as reported. What diverges from the parent's grouping is the *remediation shape*, not the
   findings.

## 11. `NOT_OBSERVED` register (this lane)

- Whether the owner will select OD-1(a) or OD-1(b) — `NOT_OBSERVED`; deliberately not decided (it is
  the owner's decision; this memo only makes the conditional semantics unambiguous).
- Whether the §7 Tier-1 allowlist/`O_EXCL`/V1 work will land before generation B's freeze —
  `NOT_OBSERVED` (a scheduling decision; §9 R9 already discloses V1's missing host surface).
- The historical baseline-producing invocation and the historical `host-discovery.json` bytes —
  `NOT_OBSERVED` (already registered at design §11; not re-opened here).
- Whether `BASELINE_ANCHOR_NOT_APPLIED` is an acceptable failure-code name to the design author —
  `NOT_OBSERVED`; the name is free in the tracked tree:

  ```text
  $ git grep -n "BASELINE_ANCHOR_NOT_APPLIED" -- . | wc -l
  0
  $ grep -rn "BASELINE_ANCHOR_NOT_APPLIED" . 2>/dev/null | grep -v "R-C-authority-security-semantics.md" | wc -l
  0
  ```

- Whether any *other* reader has already remediated MB-6/MB-7 in an unmerged lane — `NOT_OBSERVED`;
  only the frozen base tree and the two historical design blobs were inspected.
- The signed bundle's current on-disk presence (needed to re-measure `c6e5d058…`) — `NOT_OBSERVED`
  in this lane; not required, because MB-6/MB-7 are internal-consistency defects and were decided
  from the frozen text alone. No live probe was run (prohibited).
- Effective runtime model/reasoning telemetry beyond this session's declared defaults —
  `NOT_OBSERVED` (no supported runtime metadata surface was consulted; the policy-declared and
  session-declared values agree).

## 12. Final verdict

**MB-6: CONFIRMED.** **MB-7: CONFIRMED.** **NB-7: CONFIRMED** (with one escalation: §6 `:577–578`'s
Tier-0 protection claim is false as written).

The design's conditional semantics are resolvable **without** deciding OD-1 and **without** any
runtime, spec, plan, ledger or shared-contract change: retain and apply Step D clause 1 as B1 under
OD-1(a) (D-1, D-2); re-characterise OD-3/M1 as authorizing *generation B*, not a supersession (D-3);
condition Tier 2's re-anchoring on OD-1(b) (D-4 row 8); rewrite §5.5 bullet 3 so the load-bearing A16
is admissible on **both** paths while "named for non-satisfaction" still governs every other
occurrence (D-7); specify A16's content per path (D-5, D-6); and add the normative fail-closed rule
plus the `BASELINE_ANCHOR_NOT_APPLIED` code bound to the existing C7a stage so that
`OD-1(a) + OD-3/M1` cannot be read as permission to discard B1 (D-8). The replacement texts in §7–§8
are ready to apply at the named locations.

This lane is REVIEW_ONLY and produced no candidate edit; remediation is the main agent's integration
step.

## 13. Lane compliance

- Model/reasoning: `deepseek-flash` / `high` (assigned and effective; no escalation needed).
- Writes: this memo only. `git add` limited to this exact path; commit on the lane branch; **not**
  pushed. Canonical `main` and the canonical controller worktree were read, never written; no mutating
  Git command was run anywhere.
- No live Stage-B probe, no provider/network request, no model download, no dependency installation,
  no protected/archive/scored/held-out media, no entitlement/signing widening, no C² spec revision,
  no frozen-plan revision, no Gate promotion, no destructive Git, no edits outside this memo path.
