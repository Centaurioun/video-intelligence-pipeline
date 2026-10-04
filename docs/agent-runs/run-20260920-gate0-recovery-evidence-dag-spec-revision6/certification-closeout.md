# Certification closeout — Gate-0 Recovery Evidence-DAG spec **revision-6 spec-representation remediation**

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Owner:** main agent (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator and
sole spec writer.

```
PRIMARY_DISPOSITION         = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
SPEC_CERTIFIED              = NO
SPEC_READY_FOR_OWNER_REVIEW = NO_PENDING_REMEDIATION
SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW
WRITING_PLANS_INVOKED       = NO
IMPLEMENTATION_AUTHORIZED   = NO
LIVE_PROBE_AUTHORIZED       = NO
```

---

## 1. Frozen subject — immutable for the rest of this turn

```
REVISION6_SPEC_FREEZE_COMMIT   70ed8b67437a562d4fbe57193b1e3929822c6db6
REVISION6_SPEC_BLOB           93f334a07625a6ef74082c7c14b2ea156d36e969
REVISION6_SPEC_SHA256         d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
REVISION6_SPEC_LINES          1501
BYTES                         143,785
BASE (spec-writing)           c25be902fbe5e541b90b56636679bc429693c03f
PREDECESSOR (revision 5)      4addd9c26fa98a7fbb544a44d541967c084a3b42 / blob c35416c9d6b67418a18cfd504d3307f998dabd74
PREDECESSOR DISPOSITION       GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
CANONICAL MAIN                e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  (unchanged)
```

The freeze commit was created **once**, before the certification wave, and touches **exactly one path**.
Every certification lane independently re-verified the blob, sha256 and line count from its own worktree at
exactly this commit; every lane's worktree still carries spec blob `93f334a0…` at its head.
`git diff 70ed8b67..HEAD -- <spec>` is **empty**: no character of the specification was changed after the
freeze, and none will be in this turn.

---

## 2. What was closed, and what was not

| Residual | Class | Result |
|---|---|---|
| `R6-B1` — unassigned special slots −4/−6 | `UNSATISFIABLE_PREDICATE` / unclassified evidence | **CONFIRMED CLOSED** by all four lanes and the parent |
| `R6-B2` — false §1.1 authority-cell universal | `FALSE_CLAIM` | **NOT CLOSED** — see §4 |
| `R6-B3` — stale spec self-identity (`REVISION 4`) | `RECORD_IDENTITY` | **CONFIRMED CLOSED** by all four lanes and the parent |
| `R6-B4` — false `I-12`/`V-12`/`V-18` attribution | `FALSE_ATTRIBUTION` | **CONFIRMED CLOSED** by all four lanes and the parent |

Also confirmed closed by the wave: revision-5 `MB-C1` (no manually maintained exhaustive changed-section
list survives, and none was introduced) and revision-5 `FV2-B1` (`P20` has a deterministic PASS path: exactly
two modes, measurement-only set exactly two members). No prior material family was re-opened, and **no
architectural blocker was found by any lane or by the parent** — A′ is not falsified, so
`GATE0_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED` does **not** apply.

### 2.1 The substantive retention fix that is closed (`R6-B1`)

`nSpecialSlots = 7`, and the frozen revision-6 text dispositions all seven positions explicitly (§8.3):
−1 `BOUND_RETAINED_OBJECT` (`Info.plist`, Mode A); −2 `BOUND_ELIDED_MEASUREMENT` (`Requirements`, Mode B);
−3 `BOUND_RETAINED_OBJECT` (`CodeResources`, Mode A); **−4 `UNBOUND_SPECIAL_SLOT`, MUST be all-zero, no
referenced object, not a recorded evidence digest, outside Mode A, outside Mode B, outside `P20`'s
evidence-value domain**; −5 `BOUND_RETAINED_OBJECT` (`Entitlements` blob, Mode A); **−6
`UNBOUND_SPECIAL_SLOT`, MUST be all-zero, same disposition as −4**; −7 `BOUND_RETAINED_OBJECT`
(`DER-Entitlements`, Mode A). `MEASURED` on the preserved fixture, read-only and independently reproduced by
two lanes and the parent: **slot −4 = `ALL_ZERO`, slot −6 = `ALL_ZERO`**, with −1/−2/−3/−5/−7 each equal to
the `sha256` of exactly the named pre-image. The claim is scoped to **this supported seal schema**; no
universal Apple-platform meaning is asserted. A non-zero −4 or −6 fails closed under the **existing**
`P12` / `SEAL_PROJECTION_ELISION_INVALID` — no new predicate id and no new failure code was created.
`identity.json`'s unqualified "the slot digests" is replaced by a **two-kind** field set: the four
retained-object slot digests plus the one lawful-elision digest, distinguished from the explicit unbound
all-zero slot **state**. `P20`'s domain is now stated to be **recorded evidence values**, with the unbound
entries outside it, so the two-mode partition is total without inventing Mode C.

### 2.2 The record-identity and instrument fixes that are closed (`R6-B3`, `R6-B4`)

`R6-B3`: H1, the revision-identity prose and §1.1 all read **REVISION 6**; the immediate predecessor is
revision 5 with its commit, blob and disposition named and its closeout path cited; the file carries **no**
commit, tree, blob or digest of its own revision (all eight distinct 40-hex and both distinct 64-hex strings
were classified by two lanes and the parent: predecessor/authority/base/measured-constant only).

`R6-B4`: the false sentence is gone from §9.5; `I-12` and `V-12` explicitly retain their own purposes and
are stated **not** to prove the rule; `DOCUMENT_CHECK` `V-18` remains **exactly one row** and now carries
two forbidden selector classes — class A (the existing security-branch selector tokens, preserved verbatim)
and class B (retention-mode selectors: zero declared artifact fields whose declared **purpose** selects,
proposes, declares, overrides or exempts a `P20` retention mode/class, with canonical names listed for
deterministic scanning only and schema semantics governing). The §10.1 runtime-policy `retention rule` field
is explicitly excluded from class B's subject, and the retired false sentence was added to §10.5's
never-to-be-written list so it cannot be re-inherited. Count-neutral: `V`-rows stay 21, predicates 29,
codes 29, gate rows 21, tables 8.

---

## 3. Certification wave — four fresh lanes from the same freeze commit

All four lanes were spawned in one wave from exactly `70ed8b67437a562d4fbe57193b1e3929822c6db6`, each in its
own out-of-tree git worktree, `REVIEW_ONLY`, declared `deepseek-flash` / reasoning `high`, one memo, no
nested delegation. Parent-verified write scope: `git diff --name-only <freeze> <lane>` is **exactly one
path** per lane (that lane's memo), and the spec blob at every lane head is `93f334a0…`.

| Lane | Verdict | Memo commit | Memo blob (lane branch) | Disposition |
|---|---|---|---|---|
| `CV6-1-graph-predicate-gate` | **`CV6_1_CERTIFIED`** | `6cf3e77ef9d771b033a5375b5daed32d412a145f` | `1c8a8b4406190b6d160ebcf20d16f39492f144bc` | **ACCEPTED** |
| `CV6-2-s9-slots-retention-privacy` | **`CV6_2_CERTIFIED`** | `63816135627f35a76536f8d6392ac0aab6a56004` | `76b75bb01cc75a0f94f67ca4ffaa3751e38ff429` | **ACCEPTED** |
| `CV6-3-record-identity-history` | **`CV6_3_BLOCKED`** | `7780392207cb2f7b6c1a878a790c2c0dbb9bd236` | `a1b63bf52657a927f9febec780e3cf3094514e20` | **ACCEPTED — blocker CONFIRMED by parent** |
| `CV6-4-complete-adversarial` | **`CV6_4_BLOCKED`** | `b206df073e9ceaa5d0f6be41c3311d1e3facbe7a` | `ac8d456d512447e9bcab6a4bbc390f6db65027e0` | **ACCEPTED — blocker CONFIRMED by parent** |

All four memos are preserved under `docs/agent-runs/<run>/lanes/`, sanitized once for the local-user-path
class required by §12.6's forward rule (path literals only; no finding, measurement, verdict or quotation
altered); the lane-branch blobs and the pre-sanitization copies remain preserved in Git and the substitution
is recorded in the run ledger §11.

**Pass condition not met.** Per the governing rule, `FINAL_CERTIFIED` requires all four lanes `CERTIFIED`
**and** a passing parent check against the same immutable freeze commit. Two lanes are `BLOCKED` on the same
material blocker, and the parent's independent check returns `FAIL`. `SPEC_READY_FOR_WRITING_PLANS = NO`.

### 3.1 What the wave confirmed — the retention and identity work is genuinely closed

Unanimously across `CV6-1`, `CV6-2`, `CV6-3`, `CV6-4` and the parent: `R6-B1` closed, `R6-B3` closed,
`R6-B4` closed, `MB-C1` closed, `FV2-B1` closed; graph counts re-derived exactly (12 nodes, 9 stages, 5
sub-stages, 28 edges with 0 rank/self/duplicate violations, 3 non-edges = the mechanical equal-rank set,
ranks `0`…`9`); predicate↔code bijection 29↔29 with zero orphans and zero many-to-one; `P22`/`P23`
non-recursive with all 29 predicates gated and row 21 naming no predicate; all twelve §3.3 echoes re-count;
`A′`, `OD-1(a)`-only, `B1` (§8.4/§8.5/§10.2), `S8` exact-byte retention, the `S7`/`S9`/`S13` topology and
`P22`/`P23` byte-identical to the revision-5 predecessor; design ruling, C² rev-6, revision-9 plan,
`CANONICAL_CONTRACTS.md` and canonical `main` untouched; no new orphan, no unsatisfiable predicate, no
producer-selectable security or retention field.

`CV6-2` defeated all eight of its retention/privacy attacks (treat −4/−6 as object digests; put them in
Mode A; put them in Mode B; let a non-zero −4/−6 pass silently; launder a missing object through
`UNBOUND_SPECIAL_SLOT`; alter the two-member measurement-only set; break Requirements/CMS elision; change
`B1`/`S8`) and confirmed `A_PRIME_UNCHANGED = YES`, `PRIVACY_UNCHANGED = YES`.

---

## 4. Material blocker — `CV6-3-F1` (confirmed by the parent)

**The newly added §3.3 "Authority citation form" paragraph (revision-6 lines 249–255) states a universal
that is false, and it reproduces the `R6-B2` defect class inside the paragraph that was meant to relocate
the old rule.**

```
"Where a derived fact's authority is a table, that authority is cited by the table's stable identity
 (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity is authority."
```

Mechanical classification of the twelve `Authority for the echo` cells of the table immediately below it
(§3.3, r6 lines 259–270, byte-identical to revision 5's twelve rows):

```
cite a stable TABLE-* identifier:                                  8
prose-set authority (the paragraph's declared exception):          2   (§3.2; "distinct ranks in §4.3")
TABLE authority WITHOUT a stable identifier (UNEXCUSED):           2
   Sub-stages                        "row count of the §4.2 sub-stage table"
   Load-bearing machine-readable     "row count of the table directory in §17
   tables                             (each row names one stable table id)"
```

Both failing cells have a **table** as their authority, so neither falls under the paragraph's only declared
exception; the universal is **false for 2 of the 10 table-authority cells**. Read as a normative
**requirement** it is **unsatisfiable** for the `Load-bearing machine-readable tables` row, because the §17
directory has no stable identity of its own — `TABLE-NODES`…`TABLE-VERIFICATION-CHECKS` are its *rows*, not
the directory. The paragraph is therefore unsatisfiable by the document it governs.

**Why it is material, not cosmetic.**

1. It is the **same `FALSE_CLAIM` species this entire turn exists to remediate** (`R6-B2`): the revision-5
   parent confirmed the §1.1 instance as a material blocker precisely because "the universal is false for 4
   of 12 cells". Revision 6 deleted the §1.1 instance but reinstated a conditional form of the same
   universal in §3.3 instead of repairing the two unexcused cells. Hence **`R6_B2 = NOT_CLOSED`**.
2. It **contradicts a clause this same revision added** — §1.1.F: "no other section of this specification
   may claim … that … every authority cell of any table uses one particular form". A sentence of the form
   "where the authority is a table, it is cited by the stable identity" is exactly such a claim.
3. It has **no instrument**. §15 contains no check whose subject is authority-cell citation form; `V-15`
   counts the §17 directory rows, and `V-12` is explicitly scoped away from the question. This is the
   revision-5 `MB-H` pattern — a property asserted with instruments that do not re-derive it — here with no
   instrument at all.
4. §3.3 elevates the stable identity to **authority** ("that identity **is** authority"), so a citation form
   the document does not satisfy is an **authority-attribution gap**, not a style nit.

**Parent's honest account of its own check.** The parent's pre-freeze static battery and its pre-wave
re-derivation passed on every item they tested, but the parent **did not** adversarially test this newly
added sentence before the freeze. Lanes `CV6-3` and `CV6-4` independently found it; the parent then
re-derived the classification above from the frozen bytes and **confirms** it. `PARENT_INDEPENDENT_CHECK =
FAIL`.

**Repairs are NOT performed.** The specification is immutable after the freeze and the governing instruction
forbids wording fixes, reviewer-suggestion edits and non-blocking cleanup in this turn. The three minimal
repair options are recorded verbatim for the next turn (from `CV6-3` memo §A5b):

1. add `TABLE-STAGES`-style stable identities for the §4.2 sub-stage table and the §17 table directory and
   cite them in the two failing cells; or
2. extend §3.3's declared exception to name the two non-citing cells explicitly; or
3. restate the paragraph as a forward-looking writing rule explicitly marked as not-yet-universal and
   outside any check's domain.

Because this is a post-freeze material finding, the turn ends **`FINAL_NOT_CERTIFIED`** and stops, exactly
as the revision-5 turn did.

---

## 5. Non-blocking observations recorded by the wave (not repaired; union for a future turn)

* `OBS-A` / `CV6-1-B` / `CV6-3-OBS-A` — `TABLE-STAGES` retains two denotations (§4.1's nine-row stage table
  vs §17's "the stage table and the sub-stage table"); pre-existing (`CV3-F1b`), now weightier because §3.3
  makes the stable identity authority.
* `CV6-1-A` — §8.2's phrase "the generation's verifier-derived authority tuple" could be mis-read to include
  `generation_identity`; resolvable through the §7.2 table title.
* `CV6-1-B` / `CV6-2-O1` / `CV6-3-OBS-D` — the disclosed §9.5 design-record Exemption (arm (d) plus the
  `P17` design-record digest) lies outside both modes but is not a Mode C and cannot shelter generation
  evidence; pre-existing from revision 5.
* `CV6-2-O2` — `P20`'s subject list excludes the tracked run ledger; the ledger-only `S13` commit SHA
  resolves trivially under arm (c).
* `CV6-2-O3` — `S13`'s added-path set is closed in prose rather than by an "exactly" predicate (`B`'s tree
  **is** exactly closed by `P5a`).
* `CV6-3-OBS-B` — the predecessor blob `c35416c9…` internally self-identifies `REVISION 4`; revision 6 binds
  the revision-5 label to commit + blob, which is exactly the remedy the revision-5 closeout §4.3
  prescribed.
* `CV6-3-OBS-C` / `CV6-4-(2)` — §5.2's "none is described as enforced" against §13.1/§14.2 wording;
  pre-existing, already ruled non-material in revision 5.
* `CV6-3-OBS-E` — act/state wording in §16.1/§2.2.
* `CV6-4-(1)` — an arguable tension between the new §1.1.D statement that per-command line offsets are not
  asserted as current and §14.3's `scripts/…:453` measurements. **Parent adjudication: not a material
  blocker.** §14.3's offsets are explicitly base-qualified as measurements taken at this revision's
  spec-writing base `c25be902…` (historical, named base, and independently re-verified by `CV6-3`), whereas
  §1.1.D governs figures asserted as *current*; a base-qualified historical measurement is not a current
  claim. Recorded as a **candidate wording tightening for the next remediation turn**, alongside the
  `CV6-3-F1` repair, so that §1.1.D and §14.3 are unambiguously consistent.
* `NOT_OBSERVED` (CV6-1, CV6-3, CV6-4) — the preserved `.stage-b-build/StageBSandboxRunner.app` fixture is
  untracked and absent from the lane worktrees, so those lanes could not re-measure the −4/−6 `ALL_ZERO`
  values themselves. `CV6-2` and the parent did read it read-only from the main checkout and reproduced
  every quoted `MEASURED` value.

---

## 6. State reconciliation

On the FAIL verdict, the only permitted state action is to record the **actual remaining spec blocker
status**. A separate, independent, exclusive-ownership lane (`S-R6-state-reconciliation`, branch
`agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/S-R6-state-reconciliation`, base
`d1f4bc26cf922fdd3861d4d1c757aa96d768bb93`, commit `bb9befe9ce974202e7a7d04d7f37722c4a9c6a12`, cherry-picked
onto the controller branch) appended one forward-only, history-preserving entry to
`docs/gates/gate0/COORDINATOR_STATE.md` recording: the exact revision-6 freeze identity (all four values
re-derived by the lane); `SPEC_CERTIFIED = NO` with the `CV6-3-F1` blocker basis independently re-derived;
the three closed residuals and `R6-B2 = NOT_CLOSED`; `SPEC_READY_FOR_OWNER_REVIEW =
NO_PENDING_REMEDIATION`; `SPEC_READY_FOR_WRITING_PLANS = NO`; `IMPLEMENTATION_AUTHORIZED = NO`; and the
unmoved invariants. Write scope was exactly two paths, **insertions only** (`numstat` 111/0 and 333/0);
**266** pre-existing non-empty lines were all retained with **0** deleted or rewritten; the surface carries
no 64-hex digest. The parent independently verified the candidate — insertion-only and digest-free, with the
blocker basis re-derived — and that verification is a **review, not an independent certification**: the
surface therefore remains `NOT_CERTIFIED` as an attested state, and no plan may be written against the
frozen revision.

Two lane disclosures are recorded honestly: (i) the lane's base predates the certification closeout, so its
entry attributes no value to the closeout and cites the run ledger as the owning record at that base — the
statement remains true and base-qualified; and (ii) that state surface carries **one** pre-existing
whole-file local-user-path occurrence in its `Worktree:` bullet, introduced by the original portfolio-v1
init commit and **not** by this turn — recorded as a `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, disclosed and left
unrepaired because §12.6 directs historical appearances to be disclosed rather than rewritten. The inserted
region is clean, and the run ledger §11 records the resulting whole-file count honestly.

**The certified/frozen spec was never mutated during reconciliation** (`git diff 70ed8b67… HEAD -- <spec>`
is empty).

---

## 7. End state

```
SPEC_FREEZE_COMMIT            70ed8b67437a562d4fbe57193b1e3929822c6db6
SPEC_BLOB                     93f334a07625a6ef74082c7c14b2ea156d36e969
SPEC_SHA256                   d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
SPEC_LINES                    1501
SPEC_MODIFIED_AFTER_FREEZE    NO
DESIGN_RULING_MODIFIED        NO   (8259d48aac1bac40878a5288fc70e95f353431ac)
C2_SPEC_CHANGED               NO   (f0d070f6e34ca107c03c8cfd35b79b246110f4a0)
REV9_PLAN_CHANGED             NO   (f6b89017f61ffc5dce4e6b1f2fe9929b268b353f)
CANONICAL_CONTRACTS_CHANGED   NO   (c0b665d70b311dd98b7ff9f4f564b2d5750ed17b)
RUNTIME_CODE_CHANGED          NO   (docs only)
CANONICAL_MAIN_CHANGED        NO   (local == origin/main == e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b)
BUILD_OR_SIGNING_PERFORMED    NO
LIVE_PROBE_EXECUTED           NO
NETWORK_PROVIDER_ACTIVITY     GIT_ORIGIN_SYNC_ONLY
MODEL_DOWNLOAD                NO
DEPENDENCY_INSTALL            NO
PROTECTED_MEDIA_TOUCHED       NO
WRITING_PLANS_INVOKED         NO
IMPLEMENTATION_AUTHORIZED     NO
LIVE_PROBE_AUTHORIZED         NO
```

```
FORMAL_GATE0_STATE
- maturity            M3_SYNTHETIC_READY
- Stage B             NEEDS_WORK
- C12                 NOT_OBSERVED
- live v3 probe       NOT_EXECUTED
- Stage-B CERTIFIED_CANDIDATE_SHA   none
- promotion           NOT_PROMOTED
```

**`R6-B2` is the only remaining material blocker in the frozen revision-6 specification.** A future turn may
remediate it with one of the three minimal repairs in §4 and re-certify; that remediation is **not**
authorized or performed here, and the specification was not re-edited after its freeze.
