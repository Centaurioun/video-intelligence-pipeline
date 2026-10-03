# RA — Authority / owner-ruling / state surface + MB-3, MB-4, MB-12, YAGNI narrowing, design-ruling record shape

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RA` — `REVIEW_ONLY` root-cause analysis. **Write mode:** `REVIEW_ONLY`; the only file written is this memo. No git write other than the mandated `git add`/`git commit` of this single path. No push.
**Parent:** `session-b24e80aa-b6e0-45b3-a8ac-f5272bfd5c06`. No nested delegation was used.

---

## 1. Isolation preflight (recorded, with `head_sha` measured; two path fields abbreviated, see below)

```
repository_root=<repo-root>
worktree_path=<repo-root>-lanes/RA
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RA
base_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
head_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RA-authority-ruling-state.md
```

`head_sha == base_sha` → the lane is authorised to proceed; no `BLOCKED` memo is required.

**Preflight field reconciliation, disclosed.** The first two preflight fields were supplied to this lane as
absolute local paths. This lane's hard prohibition forbids transcribing any concrete local username or
home-directory prefix into any file it writes, so those two values are recorded **abbreviated**
(`<repo-root>` / `<repo-root>-lanes/RA`, preserving the shape and the sibling-worktree relation) rather than
verbatim. All other preflight fields are recorded exactly as supplied. This matches the existing
repository convention for the same class of value (revision run ledger §1 line 27: "absolute local path
deliberately not transcribed"; `MB-13`; and the CR2 lane's `"cwd":"<workspace-root>/…"` form).

Measured: `git rev-parse HEAD` → `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1`; `git rev-parse --abbrev-ref HEAD` →
`agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RA`; `git status --porcelain` → empty.
Every command in this memo was run with cwd `…-lanes/RA`. The canonical worktree
`…-gate0` was not read, written, or altered by this lane.

---

## 2. Independent verification of the frozen subject, before analysis

All five subject values re-derived from my own worktree HEAD (not taken from the task text):

| Item | Value | Observed | Result |
|---|---|---|---|
| spec path | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | present | MATCH |
| spec blob | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `git hash-object <spec>` → same | MATCH |
| spec sha256 | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` | `shasum -a 256` → same | MATCH |
| spec lines | `1099` | `wc -l` → `1099` | MATCH |
| spec modified? | NO | working tree clean; blob == worktree bytes | MATCH |

Higher-authority blobs, re-derived with `git hash-object` at HEAD and independently with
`git grep` against the pinned object ids:

| Authority | Pinned | Observed |
|---|---|---|
| `docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | MATCH |
| C² rev-6 `…2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | MATCH |
| plan rev-9 `…2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | MATCH |
| historical recovery design `…2026-09-19-…reproducibility-recovery-design.md` | `1454b4649872905ef49d12191ddfaf6e96d0481d` (declared in spec §1) | MATCH |

**One authority-identity subtlety, found independently.** `COORDINATOR_STATE.md:115` names C² rev-6 by its
**semantic** blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`, while spec §1 pins the **full-file** blob
`f0d070f6…`. Both objects exist independently (`git cat-file -e 2869bae5…` → exit 0; the difference is the four
post-approval metadata lines, per `…20260919-…recovery/lanes/C1-authority-conformance.md:108`). They are
**not** conflatable, and the new design-ruling record must state which identity class it cites. Neither
identity is a personal value.

Pre-existing tracked state was inspected only for the files this lane needed; nothing was added, deleted,
stashed, reset, cleaned, rebased or pushed.

---

## 3. `MB-3` — `generation_applicability` is an unbound normative field, and `V-14` is structurally unable to detect it

**Re-derived mechanically.** I enumerated every occurrence of the token in the frozen spec:
`grep -rn "generation_applicability" --include=*.md .` over the frozen bytes returns exactly **one spec
occurrence**, §9.2 line 581, whose `Consumed by` cell reads `P1`. The other spec occurrence is line 594
(a removal-note prose sentence). No predicate body, no closed vocabulary, no failure-code cell, and no
verification row names the field.

1. **Does `P1` read it?** No. §6.2 `P1` (line 315) enumerates `policy_decision_id`, the
   `supersedes`/`superseded_by` ordering via `decision_time`, and five classification words
   ("applicability, resolvability, digest agreement, effectiveness and consumption"). The token
   `generation_applicability` does not appear. The word "applicability" is an adjective in the
   classification list, not a field read.
2. **Does any other §6.2 predicate read it?** No. `grep -n "generation_applicability" §6.2` → 0 hits.
   The nearest candidate, `P6`, derives `generation_identity` and requires the **`S3` echo** to match; it never
   compares the ruling's field to the derived identity, and it never names the field.
3. **Is `I-12` false?** **Yes, by counterexample.** §5 line 294 asserts `I-12` "no unbound normative field",
   but §9.2 line 581 marks the field `Required = yes` and no predicate reads it. The generation-admissibility
   filter that would give the field meaning exists **only in prose**: §12.1 reachability text ("for this
   generation", line 816; "may both admit this generation", line 817) and the removal note (lines 852–854,
   "a candidate whose applicability names another generation is simply not admissible"). Moreover
   `OWNER_RULING_INAPPLICABLE` — the code §9.3 item 6 designates as the **applicability** code — is defined at
   line 820 as `applicable_spec`/`applicable_plan` mismatch **or empty `authority` only**, i.e. without the
   field. So the field is not merely unread; it is bypassed by the code that was supposed to consume it.
4. **Can `V-14` detect it?** **No, and this is the structural part of the defect.** `V-14` (line 997) reads:
   "every `Required = yes` field of §9.2 names a predicate that exists in §6.2", expected "zero unconsumed".
   That is a **name-existence** test over one table cell. The cell names `P1`; `P1` exists. `V-14` therefore
   returns zero unconsumed and the defect is invisible. §16 lines 1083–1084 claims this class was fixed
   ("a 'consumed by' cell could not be resolved by the check that named it") — the claim is false for exactly
   this mechanism: resolving a *name* is not resolving a *read*.

**Adjacent instances I found by the same instrument (the class is wider than the one reported field).** In the
artifact model, `S3` (line 113) carries `execution_mode` and "the target-safety reference", and `S3`/`S6`'s
"applicable spec/plan blobs" are policy-bearing. Of these:
- `execution_mode` is named by **no** §6.2 predicate anywhere;
- `target_safety_validation_ref` is named by **no** §6.2 predicate, because target safety was deliberately
  deferred (§13.4 line 958 says the reference is "carried in `S3`" while creating "no predicate, node or
  failure code for it").
Neither is in §9.2's `Required = yes` table, so `V-14` cannot reach them **by construction**. They are
admissible only under §11.1 clause (2) or (4), and the spec never cites either clause for them. This is the
same `I-12` failure in a surface the check was never built to see.

**Minimum correction.** Under OD-1(a)-only narrowing the correct minimum is **deletion, not binding**:
`generation_applicability` has no consumer because nothing generation-scoped is resolved; drop the field with
the branch machinery (§6 below). Then, so the class cannot recur invisibly:
(i) give `I-12` a stated mechanical instrument (`V-14` rewritten to require the named predicate's **text** to
reference the field, or to check a closed field→consumer table), and (ii) either bind
`S3.execution_mode` / `target_safety_validation_ref` to a named predicate or explicitly justify each under a
cited §11.1 clause. **This does not alter A′** — no seal, digest, rank, `S8`/`S9` or B1 property changes.

---

## 4. `MB-4` — the surviving producer-election channel: which comparison binds, and what a producer can vary

**The binding comparison, named exactly.** §12.1's `OWNER_RULING_INAPPLICABLE` (line 820) reads:

> "`applicable_spec`/`applicable_plan` differ from this generation's **`S3`** blobs, or `authority` is empty"

That is the **only operative applicability test**. `S3` is `RUN_CONFIG`, owner **producer** (§3.1 line 113),
and one of its declared members is "applicable spec/plan blobs". So the security-relevant value bound by that
comparison is **which candidate ruling is admissible** — and, through admissibility, which
`od_1_reading ∈ {a, b}` is elected — and the value is **producer-authored (`S3`), not verifier-derived**.
`P1` never compares anything against the verifier-derived `generation_identity`; `P6` derives that identity and
checks only the **echo**, and `P3` checks only the **echoed reference**; `P7` binds the write root and its
provenance token only; `P22` requires only that declared references *resolve*. There is therefore no predicate
that (a) resolves the governing spec/plan blob identity from repository authority or (b) compares `S3`'s
declared blobs to any verifier-derived value.

**Every field a producer could vary to change policy, and its current effect.**

| # | Field a producer controls | Producer-authored? | Currently changes policy behaviour? |
|---|---|---|---|
| 1 | `S3.applicable_spec_blob` / `S3.applicable_plan_blob` | **YES** | **YES — live election channel.** Sets each candidate's `OWNER_RULING_INAPPLICABLE` outcome, hence the admissible count, hence `od_1_reading`. |
| 2 | `S3` generation-identity echo | echo of a verifier-derived value | **NO** — a mismatch fails closed (`P6`/`P3`). But `P6`'s four derivation inputs are themselves unbound (CR2 `D4`); if the verifier sources `applicable_spec_blob`/`applicable_plan_blob` from `S3`, the derivation ceases to be independent and this row collapses into row 1. |
| 3 | `S3` echoed ruling reference | **YES** | **NO** — `P3` fails closed on disagreement (`OWNER_RULING_BRANCH_CONFLICT`). |
| 4 | `S3.execution_mode` | **YES** | **NO — no predicate reads it.** Dead today; a future binding would make it a channel. |
| 5 | `S3.argv` | **YES** | **NO** — no predicate reads it; admissible only under §11.1 (2)/(3). |
| 6 | `S3` declared output root + provenance token | **YES** | **NO** — bounded by `P7` against the verifier-resolved effective write root; fail-closed only, cannot elect a branch. |
| 7 | `S3.target_safety_validation_ref` | **YES** | **NO — no predicate reads it** (target safety deferred). Dead. |
| 8 | branch/scope token | — | **Removed in revision 2.** `scope` and `STANDING` were deleted; no branch token remains. |
| 9 | `generation_ordinal` (a `P6` input) | derived from committed `S10` manifests, which are producer-authored | **Indirect.** Affects the identity term only; reuse/mismatch fails closed. Not a branch election under OD-1(a)-only. |
| 10 | `S5.generation_applicability` (owner-authored, not producer) | owner | **NO — unread** (`MB-3`). This is the field whose correct binding would have closed row 1; its unread state is what leaves row 1 open. |

**Answer to "is there a surviving producer-election channel?" — YES.** The channel is
`S3.applicable_spec_blob`/`S3.applicable_plan_blob` → `OWNER_RULING_INAPPLICABLE` → admissible count →
`od_1_reading`. This is exactly the `MC-3`/`RC-C` class the revision claims to have addressed (§15.1 line 1042
says "**Addressed by externalization plus binding; enforcement remains Tier-1**"). Externalization moved the
selector's *author* to the owner; **binding was not delivered**, and the applicability comparison was left on
the producer side.

**Minimum correction, two admissible routes, one of which is strictly better here.**
- **(M4-a) Bind instead of elect.** Require the verifier to resolve `applicable_spec`/`applicable_plan` from
  repository authority and let `S3` only echo, with a mismatch failing closed. This is the correction the
  revision-2 closeout recommends. It costs a new verifier-derivation obligation, a bound provenance statement
  for all four `P6` inputs, and either a new failure code or a widened
  `OWNER_RULING_BRANCH_CONFLICT`.
- **(M4-b) Remove the branch (recommended, and the YAGNI minimum).** Under OD-1(a)-only there is no branch to
  elect; `applicable_spec`/`applicable_plan` lose their only consuming code, `OWNER_RULING_INAPPLICABLE`
  itself drops, and the channel **ceases to exist by construction** rather than being constrained. Absence has
  no residual failure mode; a bound channel does.

Either route **does not alter A′**: the seal `S9`/commit `B`, `S8`, B1, `P13`, the measurement-subject rule,
the reference classes, the retention rule and the additive chain are all orthogonal to the owner-ruling layer.
Flag: **no A′ alteration.** Note also that M4-b strengthens §15.1's `MC-3` disposition from
"addressed … enforcement remains Tier-1" to **structurally eliminated** for the election property.

---

## 5. `MB-12` — authority provenance: where the rulings live, whether §9.1 is self-violated, and the false grep claim

### 5.1 Where the applied rulings actually live (measured)

`git grep` over all tracked paths for each applied code shows the **only** home in which all seven appear
together as *applied* content is:

`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md` **§2, lines 49–57** —
a seven-row table (`OD-1`, `OD-4`, `OD-6`, `OD-8`, `OD-9`, `OD-C1`, `OPEN-B2`), cited from spec §2 lines
77–97. The ledger itself declares at lines 59–66 that this is a "producer-owned prose section",
"carries no `policy_decision_id` and no digest", that the §9.1 authority path "does not exist", that
"**no authorization may be derived from these rulings**", and that the underlying direct owner instruction is
`NOT_OBSERVED` from the repository itself.

**My independent addition, stronger than any certifier memo recorded.** `OD-C1` and `OPEN-B2` are, in their
**originating** documents, explicitly *proposals*, not decisions:
- `…run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-C-reproducibility-lifecycle.md:583` —
  `## 10. New finding — retention vs data minimisation (proposed `OD-C1`; **not decided here**)`;
- same file `:604` — "Options (owner decision; **`OD-C1` is proposed, not decided, and is distinct from
  `OD-1`…`OD-9`**)";
- `…/LANE-B-owner-authority-binding.md:756` — `OPEN-B2` appears as an **open question** with a
  stated preference ("Prefer generation-scoped; permit `STANDING` only by explicit typing"), and `:678` refers
  to it as a question, not a ruling.

And `OD-1`, `OD-4`, `OD-6`, `OD-8`, `OD-9` belong to the **recovery design's own** required-decision set
(`docs/audits/2026-09-19-…reproducibility-recovery-design.md` §10, `### OD-1` at line 1041), whose governing
state surface records all nine as **undecided**. So the frozen spec §2 table converts (i) two *proposals* and
(ii) five *undecided* decisions of a **different surface** into *applied design rulings*, with no owner-authored
record of the conversion. That is the precise defect, and it is broader than "the home is a ledger prose
section".

**Homonymy hazard, measured and material.** Two different decision texts share the token `OD-1(a)`:
- *recovery design* `OD-1` = "Which artifact does Step D's byte-invariance name?" (design line 1041), option
  (a) = the `codesign` extraction of the signed bundle's embedded entitlements (line 1044);
- *evidence-DAG spec* §2 line 79 = "`OD-1(a)` SELECTED — Historical baseline condition **B1 remains active**".
The two are *substantively compatible* (both mean the retained baseline stays mandatory) but they are **not
the same decision record**, and the state surface L102's "all nine owner decisions `OD-1`…`OD-9` remain
undecided" speaks only to the former. A reader cannot tell from repository evidence which surface a given
`OD-1(a)` citation belongs to. Minimum fix: the narrowed spec must cite the evidence-DAG reading under a
non-homonymous token (e.g. `BASELINE_RETAINED` / `RD-DESIGN-OD-1(a)`), and the ruling record must name both
surfaces explicitly.

### 5.2 Is the spec's own §9.1 rejected-homes list violated? **YES.**

§9.1 lines 564–568 lists as **rejected** homes: `docs/decisions/`; `docs/architecture/`; `docs/audits/`; **"a
run-ledger prose section (producer-owned, no id, no digest, no machine-checkable selection)"**; `docs/goals/**`.
§2 lines 90–92 states the rulings "are recorded as a durable tracked home in this turn's ledger
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`". The declared home is
therefore the fourth rejected entry, verbatim, including all three of its stated disqualifiers. §2 line 94
then adds the self-rule "A revision of this specification must not cite an owner ruling whose only home is
prose" — and does exactly that three lines later. The violation is internal and re-derivable from the frozen
bytes alone.

**Additional, unreported defect in the same block.** §9.1 line 560 asserts that creating
`docs/gates/gate0/rulings/` "is a Tier-1 prerequisite (§13.2)". Measured: **no §13.2 row creates that
directory or that home.** The only §13.2 rows that mention a ruling are rows 2 and 3 (lines 889–890), which
are the resolver rows that the narrowing deletes. So the citation is a dangling prerequisite reference, and
the `TIER1` classification of the home is unsupported. (It should not be `MACHINE_REQUIRES_TIER1` at all: the
home's existence is checkable by `git cat-file -e` today, i.e. a `DOCUMENT_CHECK` or a
`MACHINE_AVAILABLE_NOW` check once the record lands.)

### 5.3 The "no hits at this base" grep claim: **FALSE at HEAD**, and not evaluable as written

Spec line 93–94 and ledger line 43 both assert that `grep -rn GENERATION_SCOPED_ONLY .` returns no hits
("0 tracked hits"). Exact measured output at my HEAD, cwd `…-lanes/RA`:

```
$ grep -rn GENERATION_SCOPED_ONLY . > /tmp/out 2>&1 ; echo "exit=$?"
exit=0
$ wc -l < /tmp/out
      31          # 31 matching LINES
$ cut -d: -f1 /tmp/out | sort -u | wc -l
       9          # in 9 tracked files
$ cut -d: -f1 /tmp/out | sort | uniq -c | sort -rn
   5 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/LANE-D-failure-vocabulary-n8-verification-target-safety.md
   4 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/LANE-B-owner-ruling-default-b1-allowlist.md
   4 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/CR4-privacy-vocabulary-completeness.md
   4 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/CR3-security-seal-s8-tier1.md
   4 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/CR2-authority-ruling-b1-allowlist.md
   3 ./docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
   3 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md
   2 ./docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md
   2 ./docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/CR1-graph-chronology-commit-topology.md
$ git grep -o GENERATION_SCOPED_ONLY HEAD -- . | wc -l
      34          # 34 token OCCURRENCES
$ git grep -c GENERATION_SCOPED_ONLY edfbd67dac384d417c460a1dc53fd714dc9c9b5f -- .
[no output]  exit=1        # 0 at the spec's DECLARED spec-writing base
$ git grep -o GENERATION_SCOPED_ONLY 01d479440fa303bfd9e663d732f36b369c65f00c -- . | wc -l
      14          # 14 at the revision-2 freeze commit — matches CR3/CR4
$ grep -n GENERATION_SCOPED_ONLY <spec>
85:| **`OPEN-B2`** | RESOLVED for this design as **`GENERATION_SCOPED_ONLY`** …
93:… `grep -rn GENERATION_SCOPED_ONLY .` …
594:`OPEN_B2` is resolved as `GENERATION_SCOPED_ONLY`, `generation_applicability` carries the identity
```

**Finding, with the distinction the certifiers did not draw.** At the declared **spec-writing base commit**
`edfbd67…` the token count is 0 (exit 1) — so a *substituted* command `git grep … edfbd67…` was true. But the
sentence in the document writes `grep -rn GENERATION_SCOPED_ONLY .` and says "at this base". Read literally —
a recursive grep of the working tree — the claim was **already false at the moment it was written**, because
line 85 of the same file had introduced the token two paragraphs earlier; and it is false at every commit from
the freeze onward, at my HEAD by 34 occurrences in 9 files including both files that assert zero. The claim is
therefore **not evaluable as written**: it is true only if one silently replaces the command with a different
one against the base commit. That is a record-honesty defect of the same class as the predecessor's recorded
false `PASS`, and the minimum correction is to **delete the sentence** and state the provenance position
without a measurement it cannot support.

### 5.4 Minimum correction for `MB-12`

1. **Delete** the false grep sentence (spec lines 93–94) and the ledger's "0 tracked hits" (ledger line 43);
   replace with the true, evaluable statement ("the token did not exist at the spec-writing base commit
   `edfbd67…`; it occurs N times at this revision because this revision introduces it").
2. **Create the lawful home.** Land the design-scope decisions as a real artifact at the §9.1 authority path
   `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` (§7 below gives its shape),
   with a `policy_decision_id` and the whole-file digest subject. Then §2 cites a **non-prose** home with an id
   and a digest, and the §9.1 rejected-homes rule is satisfied instead of violated.
3. **Demote §2's table** to a pointer at that record, and stop calling the ledger a "durable tracked home" for
   rulings.
4. **Disambiguate the homonymy** (§5.1) and state which items were previously *proposed* (`OD-C1`,
   `OPEN-B2`) versus *undecided on another surface* (`OD-1`, `OD-4`, `OD-6`, `OD-8`, `OD-9`).
5. **Reconcile the state surface forward-only** (§8) and correct §9.1's dangling "Tier-1 prerequisite (§13.2)"
   citation.
6. **Not repealed, but strengthened by narrowing.** Because OD-1(a) is the fail-closed default, the narrowed
   design's B1 mandate does **not depend on any owner ruling at all**; the record then documents a design
   decision rather than conferring a security property. Stating that explicitly is the strongest available
   answer to CR3/CR4's "no authorization may derive from these rulings" objection.

**A′ impact: none.** The home, the record, the grep sentence and the state append touch no seal, digest, rank,
predicate that survives narrowing, or retention property.

---

## 6. YAGNI narrowing to `OD-1(a)`-only — every load-bearing location, and the minimum coherent reduction

Governing requirement restated as four testable properties:
**(Y1)** no Generation-B producer chooses a security branch; **(Y2)** no current runtime field may disable B1;
**(Y3)** no current resolver chooses between (a) and (b); **(Y4)** no supersession/delta machinery is
load-bearing.

### 6.1 Per-location disposition

`MUST DROP` = the location is load-bearing only for the `OD-1(b)` live branch (or for the (a)/(b) election)
and must not remain as normative content. `MAY REMAIN BY REFERENCE` = at most a single non-normative historical
disclosure sentence, provided it appears in **no** counted table row, **no** closed vocabulary, **no** predicate
body and **no** §13.2 row, and is not reachable by any check.

| # | Location (frozen lines) | Why it is (b)-only | Disposition |
|---|---|---|---|
| 1 | §3.1 `S5` `OWNER_RULING` row (115) | Exists only because a generation-scoped ruling may resolve; with no branch there is nothing to resolve | **MUST DROP** the row |
| 2 | §3.1 `S6` `OWNER_DELTA` row (116) | The row's own text: "present **only** on the `OD-1(b)` path" | **MUST DROP** |
| 3 | §3.2 conditional-node prose + counts (133–136, 144–145) | "`S5` is conditional/nullable"; always-present = 12 | **MUST DROP** the conditionality prose; counts become 12 declared / 12 always-present |
| 4 | §4.1 `N1` action + failure column (165) | "Resolve the external owner ruling, if any (`S5`; `S6` only on the `OD-1(b)` path)"; its failure column is entirely §12.1 owner-ruling codes | **MUST DROP** the resolution clause; `N1` survives as "freeze `S4`" → stage count stays 9 |
| 5 | §4.2 `N6b` `may record` list (186) | Names `S6` | **MUST DROP** `S6` from the list |
| 6 | §4.3 rank map (204–205) | `S5` rank 0, `S6` rank 1 | **MUST DROP** the two members. Ranks `0`…`9` all remain non-empty (`0:{S0}`, `1:{S1,S3,S4}`) → **rank groups 10 → 10**; no renumbering is required or performed |
| 7 | §4.4 edges 2, 3, 17, 23, 27 (215, 216, 230, 236, 240) | Every `S5`/`S6` in-edge; the `PASS (conditional)` markers | **MUST DROP** all five rows |
| 8 | §4.5 non-edges 1, 4, 6, 7 (263, 266, 268, 269) | `S0⊥S5`, `S1⊥S6`, `S3⊥S6`, `S4⊥S6`; the row-6 basis is entirely about the (b) echo | **MUST DROP** all four; rank 0 has no pair, rank 1's three pairs (rows 2, 3, 5) remain |
| 9 | §5 `I-6` (290) | "owner-only branch in-edges (the selector's in-edges …)" — there is no selector | **MUST DROP** → invariants 12 → 11 |
| 10 | §5 `I-12` (294) | Not (b)-only, but currently falsified (`MB-3`) | **MUST KEEP and instrument** |
| 11 | §6.2 `P1` (315) | Candidate enumeration for the branch | **MUST DROP** |
| 12 | §6.2 `P2` (316) | Fail-closed default *for the branch*; its content survives as one unconditional invariant sentence | **MUST DROP** the predicate; **KEEP** the property, restated as "`b1_mandatory` is not a field; no artifact field may disable B1" |
| 13 | §6.2 `P3` (317) | Echo/token coherence across a branch | **MUST DROP** |
| 14 | §6.2 `P4` (318) | Post-anchor owner-act retargeting | **MUST DROP** |
| 15 | §6.2 `P5` (319) | One-shot ruling consumption | **MUST DROP** |
| 16 | §6.2 `P6` (320) | Not (b)-only, but its four inputs are unbound (`MB-4` row 2) | **KEEP; MUST BIND all four inputs to repository authority** |
| 17 | §6.2 `P17` (331) | The `OD-1(b)` supersession delta | **MUST DROP** |
| 18 | §8.4 `EXTERNAL_OWNER_RULING_REFERENCE` class + arm (d) (523, 528) | Externalises the ruling decision into the generation graph | **MUST DROP** the class and arm (d) → three classes/arms; the ruling record then resolves as an ordinary path/blob/commit reference |
| 19 | §8.5 arm-(d) exemption sentence (540–541) | Owner artifacts `S5`/`S6` | **MUST DROP** |
| 20 | §9.2 field table (575–589) | 13 rows; 11 are branch machinery | **MUST DROP** `generation_applicability`, `od_1_reading`, `baseline_policy`, `supersession_permitted`, `applicable_spec`/`applicable_plan`, the four `OD-1(b)` record fields; **MUST DROP** `supersedes`/`superseded_by` **in their generation-scoped sense**; **KEEP** `policy_decision_id`, `authority`, `decision_time`, `expires_at`, `decision`, and re-purpose `supersedes`/`superseded_by` + `revocation_ref` as **design-record-to-design-record** links only |
| 21 | §9.2 closed vocabularies + removals (591–597) | `od_1_reading ∈ {a,b}` is the branch vocabulary; `{RETAIN_AND_APPLY, SUPERSEDED}` and `{YES,NO}` are branch fields | **MUST DROP** all three vocabularies; the reading becomes an immutable design constant with no runtime voting token |
| 22 | §9.3 (599–623) | Candidate identity, dedup, precedence — all branch | **MUST DROP** in full |
| 23 | §9.4 (625–643) | `resolution_state` table, four arms, `S5` ABSENT | **MUST DROP** the section and table; **KEEP** one property sentence: the default is unconditional and is not a branch |
| 24 | §9.5 (653–660) | Post-anchor amendment / supersession detection | **MUST DROP** |
| 25 | §9.6 (662–692) | `KEEP` — explicitly "**branch-independent** and evaluated on every generation" | **KEEP unchanged** |
| 26 | §9.7 (694–712) | `KEEP` — the constant is normative authority, no field parameterizes it (already Y2-compliant) | **KEEP**; add the sign/attestation vocabulary for the design record (§7) |
| 27 | §12.1 ten `OWNER_RULING_*` codes + `SUPERSESSION_DELTA_INVALID` (816–825, 843) | Every one of the 11 is branch machinery; their reachability cells cite branch constructs | **MUST DROP** all 11 |
| 28 | §12.2 (862–867) | Generically true, but its motivating example is the owner branch | **KEEP** the no-false-single-stage invariant; **MUST DROP** the owner-branch rationale sentence |
| 29 | §13.2 rows 2, 3, 4, 5, 6, 16 (889–893, 903) | Resolver, default-path, echo, post-anchor, one-shot, (b)-delta fixtures | **MUST DROP** all six |
| 30 | §13.3 ruling-home claim (926–927) | "the ruling home does not exist (`docs/gates/gate0/` contains only `COORDINATOR_STATE.md`)" becomes false once the record lands | **MUST UPDATE** to the post-record state |
| 31 | §13.4 `target_safety_validation_ref` carried in `S3` (958) | Not (b)-only; an `I-12`-class unbound field | **MUST** either bind or explicitly justify under §11.1(4) |
| 32 | §14 `V-21` (1004) | Ruling candidate uniqueness + no-ruling default | **MUST DROP** |
| 33 | §14 `V-27` (1010) | Runtime default-check fixture over 0/2 admissible rulings | **MUST DROP** |
| 34 | §14 `V-14` (997) | Not (b)-only, but name-existence-only (`MB-3`) | **MUST STRENGTHEN** (or replace with a field→consumer table check) |
| 35 | §14 `V-20` (1003) | Its scan target includes the `STANDING` token | **MUST DROP** the `STANDING` target from the scan |
| 36 | §16 counts + "five tables" prose (1074–1088) | All six figures change; "five" vs six enumerated is already a defect | **MUST UPDATE** every figure; also fix "five" → six |
| 37 | §1.1 delta rows 5 and 6 (42–43) | Row 6 claims the `S5`-nullable/`STANDING`/`baseline_value` repair; row 5 claims the candidate-identity repair. Both describe machinery this narrowing deletes | **MUST ANNOTATE** as superseded by the narrowing, or drop |
| 38 | §2 ruling table + provenance paragraph (77–97) | Applies branch rulings from a rejected home | **MUST REPLACE** with a pointer at the design-ruling record (§7) |
| 39 | §15 RC-C row + §15.1 `MC-3` (1032, 1042) | "the selector lives in the owner nodes"; "addressed … enforcement remains Tier-1" | **MUST UPDATE** to "there is no selector" / structurally eliminated |
| 40 | §15.3 residual `R12` (1059–1061) | Keeps verifier-role artifacts as a residual — unrelated to (b) | **KEEP** |
| 41 | §6.2 tier note (342–347) | Says `MEASURED` shows "the ruling home … absent" | **MUST UPDATE** the subject list to the narrowed set |
| 42 | §4.6 acyclicity (271–275) | Generic; unaffected | **KEEP** |

**On "may it remain by reference as non-executable historical discussion?"** For items 1–3, 6, 8, 12, 17,
20–23, 27, 29, 32–33 the answer is **no** — they must be *dropped*, not demoted, because a retained row in a
counted table is normative by construction (§4.4 line 210: "No dependency may be inferred from prose; no
dependency exists that is not listed here"; and §12.1's vocabulary is closed). The **only** permitted survival
is a single non-normative historical sentence, and the cheapest lawful form is to **reference the frozen
revision-2 blob** `1c0bc3e9…` and its `NOT_READY` closeout by path, rather than to reproduce any part of the
(b) machinery in the new revision. That is the minimum: one pointer, zero rows.

### 6.2 Count consequences (mechanically re-derived from the frozen tables; not asserted from the task text)

I re-counted every table by row-regex over the frozen blob, then removed exactly the rows listed above:

| Quantity | Frozen rev-2 | Narrowed | Derivation |
|---|---|---|---|
| Declared node count | **14** (`S0`…`S13`) | **12** | −`S5`, −`S6` |
| Always-present node count | **12** | **12** | the two conditional nodes cease to exist; 12 become all-present. The two values now coincide and must both be stated, with the "must not be conflated" sentence removed as moot |
| Stages | **9** | **9** | `N1` survives as "freeze `S4`" |
| Sub-stages | **5** | **5** | unchanged |
| Rank groups | **10** | **10** | ranks `0`…`9` all still non-empty; **no renumbering** |
| Dependency edges | **38** | **33** | −5 rows (2, 3, 17, 23, 27) |
| Declared non-edges | **7** | **3** | −4 rows (rank-0 pair and the three `S6` pairs) |
| Predicates | **26** | **20** | −`P1`,`P2`,`P3`,`P4`,`P5`,`P17` |
| Distinct failure codes | **33** | **22** | −10 `OWNER_RULING_*` −`SUPERSESSION_DELTA_INVALID` |
| Indexed invariants | **12** | **11** | −`I-6` |
| `N8` gate rows | **23** | **17** | −rows 2, 3, 4, 5, 6, 16 |
| Verification checks | **28** | **26** | −`V-21`, −`V-27` |
| §9.2 field rows | **13** | **5 + 3 re-purposed** | survive: `policy_decision_id`, `authority`, `decision_time`, `expires_at`, `decision`; re-purposed to design-record links: `supersedes`/`superseded_by`, `revocation_ref` |

**Recommended, optional +1.** The minimum reduction leaves `Y4` unguarded: nothing checks that no
supersession/delta machinery reappears. A single replacement `DOCUMENT_CHECK` — "no §6.2 predicate, no §9.2
vocabulary token and no artifact field may express a branch other than the retained baseline; `b1_mandatory`
is not a field" — restores the instrument at verification count **27**. I report **26 as the minimum and 27 as
the recommended** value; the count must be stated once and used consistently (§3.2, §16 and `V-8`-class rows),
because inconsistent counts are `MB-2`'s defect class.

**Minimum coherent reduction, one sentence.** Delete the owner-ruling-resolution layer (`S5`, `S6`, `P1`–`P5`,
`P17`, §9.3–§9.5, the eleven codes, the six `N8` rows, `V-21`/`V-27`, `I-6`, and §8.4's external-ruling class),
keep `N1` as the `S4` freeze, keep §9.6/§9.7/§9.1 (repurposed)/B1/`P6`/`P13`/`P26`, replace §2's prose home
with the §9.1 design-ruling record, add one unconditional-B1 invariant and one branch-absence document check,
and update every count listed above.

**A′ impact: none.** A′ is defined at §2 lines 69–75 as the privacy-reduced, content-addressed,
CodeDirectory-anchored `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` absorbed by `S9`, and its properties are the §2
principles P-A/P-B/P-C, §7.3–§7.6, §8.6, B1/`P11`, `P13`, `P15`, `P16`, `P22`–`P24`. The deleted machinery is
an owner-ruling layer that A′ never consumed: no seal member, no digest home, no rank, no retention rule and no
reference class that A′ relies on is `S5`, `S6`, `P1`–`P5` or `P17`. I checked each of A′'s load-bearing
elements against the drop list and found **no intersection**. One caution for the remediating turn: dropping
`S5`/`S6` changes the declared node count and the edge/non-edge tables, so `V-1`, `V-4`, `V-5`, `V-7` and §3.2
must be updated **together**; a partial update reproduces `MB-2`.

---

## 7. Design-ruling record shape — a lawful instance, and the DESIGN AUTHORITY / runtime-policy line

### 7.1 What `CANONICAL_CONTRACTS.md` §5 actually requires, and the honest limit

§5 (the `policy_decision` contract) supplies, verbatim:

```
policy_decision_id + authority + decision_time + expires_at
source_revision_ids and source occurrence contexts
sensitivity/consent state + purpose
allowed artifact types + processing boundary/provider family/model
approval reference + retention/deletion rule
egress manifest digest + request/spend/byte limits
decision = ALLOW | DENY | EXPIRED | REVOKED
```

and its invariant text: "Dispatch validates a currently effective `ALLOW` decision before producing a
non-discovery artifact or **egressing any governed byte**"; "Any source revision, occurrence context, purpose,
artifact type, provider/model/family, or retention change requires a new decision"; §1's row: "exact
subjects/actions, authority, validity, retention, revocation links — **Effective permission is recomputed at
use time**"; and "Gate 0 has local-only policy decisions."

**The honest limit, which the new record must state rather than paper over.** §5 is a **content-governance and
egress** contract: it authorises the movement of governed bytes from a named source revision to a named
processing boundary. A **design-scope** ruling authorises no dispatch and no egress, governs no source
revision, and has no egress manifest. If the new record claims to be a §5 `policy_decision` instance while
omitting `source_revision_ids`, `sensitivity/consent state + purpose`, `allowed artifact types + processing
boundary/provider family/model`, `egress manifest digest + request/spend/byte limits`, that is a **false
conformance claim of exactly the record-honesty class this remediation exists to remove**. The lawful minimum
is therefore: instantiate §5's **identity / validity / retention / revocation** minimum, and declare every §5
field the record does not carry as explicitly **NOT_APPLICABLE, with a reason** — or carry it with the value
`NONE` / `LOCAL_DESIGN_SCOPE_ONLY`. Silence is not an option.

### 7.2 Required fields for a lawful instance

| Field | Required | Value / rule |
|---|---|---|
| `policy_decision_id` | yes | `<RULING_ID>` = the file stem `2026-09-20-recovery-evidence-dag-design-ruling`, per §9.1 |
| `authority` | yes | **non-empty, and non-personal.** §9.2 says "owner identity as recorded in the authoring commit" — but §11.4/OD-C1 forbid a human-readable certificate common name, email address or personal name in tracked evidence. The value must therefore be a **role/authority-class token** (e.g. `DIRECT_OWNER_INSTRUCTION`), never a name, CN, email or team identifier |
| `decision_time` | yes | one closed format (ISO-8601 UTC); the instant validity is evaluated against |
| `expires_at` | yes, may be `null` | **`null`** for a design decision, with the stated reason: a design decision does not lapse by time; it lapses only by explicit supersession or revocation |
| `decision` | yes | §5's closed set `{ALLOW, DENY, EXPIRED, REVOKED}`; the record states `ALLOW` **scoped to `subjects` only**, and states explicitly that this is **not** a per-generation grant |
| `subjects` / `actions` | yes | the exact design subjects (the governed spec path + blob; architecture option A′; the branch scope "no branch — baseline retained") and the exact action authorised (`RECORD_DESIGN_DECISION_ONLY`). This is the analogue of §5's exact-subjects/actions requirement |
| `design_scope_statement` | yes | the DESIGN AUTHORITY / FUTURE GENERATION-SPECIFIC RUNTIME POLICY DECISION line (§7.3) |
| `retention_rule` | yes | the record is durably retained; an amendment creates a **new** record; the prior record is never rewritten |
| `supersedes` / `superseded_by` | yes, may be `none` | design-record → design-record links only (§7.4) |
| `revocation_ref` | yes, may be `none` | design-record → design-record, or a commit, or `none` |
| `claim_class` | yes | exactly `DURABLY_RECORDED_DESIGN_DECISION` **and** `REPOSITORY_RESOLVABLE`; plus a `forbidden_claims` list |
| `exclusions` | yes | §7.5 |
| machine-readable form | yes | Markdown with **one canonical-JSON fenced block**; the **whole file** at the pinned commit-path is the digest subject (so rationale and machine-checked content cannot diverge) — per §9.1 |
| §5 fields not carried | yes | declared `NOT_APPLICABLE` with reason: `source_revision_ids`, `source occurrence contexts`, `sensitivity/consent state + purpose`, `allowed artifact types + processing boundary/provider family/model`, `egress manifest digest`, `request/spend/byte limits` |
| own commit SHA / blob id | **must NOT appear** | a file cannot contain the hash of the commit that contains it (no hash fixed point) — the same rule §3.1 lines 126–129 applies to `S7`'s and `B`'s SHA. The *reference to* the record (path, blob, commit, strict ancestry, id) lives in the spec and the state append, never inside the record |

### 7.3 Where the record must draw the DESIGN AUTHORITY / FUTURE RUNTIME-POLICY line

- **DESIGN AUTHORITY (this record).** It selects the *design contract*: that the recovery-evidence design
  supports only the retained-baseline reading; that B1 is mandatory, byte-exact and **unparameterizable**; that
  no branch selector, no runtime owner-ruling resolver and no supersession/delta machinery exist. It binds the
  **spec text**, not any run.
- **FUTURE GENERATION-SPECIFIC RUNTIME POLICY DECISION (a different, not-yet-existing record).** A record that
  binds one concrete generation's runtime inputs, if one is ever needed. The narrowed spec must contain **no
  consumer** of such a record. If a future turn introduces one, it must arrive with its own predicate, its own
  named failure code and its own owner decision — i.e. a new design revision — never as a field of this one.
- **The line, stated as a testable rule.** *No field of this design record may be read at generation runtime;
  and no generation artifact may cite this record as authority.* The spec may cite it for **provenance only**,
  by `(repository_path, blob_id, commit_id, strict_ancestry)` resolved as an ordinary path/blob/commit
  reference — which is why §8.4's external-owner-ruling class and arm (d) become unnecessary (§6.1 item 18).

### 7.4 Supersession and revocation semantics

Append-only. The only lawful supersession is a **new** record whose `decision_time` is strictly later and whose
`supersedes` names the prior `policy_decision_id`; the prior record's bytes and its `decision` value are never
rewritten — its **effect** lapses forward. Revocation is recorded the same way via `revocation_ref`. A
superseded or revoked record remains readable and `REPOSITORY_RESOLVABLE`. Consumers must **recompute** the
effective decision at use time from repository authority (this is the design-scope reading of §5's "Effective
permission is recomputed at use time"), never from a cached or echoed copy. **Explicitly excluded** from the
record: `superseded_value`, `replacement_value`, `owner_visible_delta`, `historical_value_retained` — those are
the generation-scoped `OD-1(b)` supersession-delta fields (§9.2 line 589) and their presence would reinstate
the machinery the narrowing removes.

### 7.5 Explicit exclusions the record must carry

It authorises **no** implementation, **no** implementation plan, **no** live probe, **no** generation
execution, **no** entitlement or signing widening, **no** cloud/provider egress, **no** model download, **no**
dependency install, **no** Gate promotion, and it resolves **no** decision outside the design scope it names —
in particular it neither takes, decides nor pre-empts the recovery-design `OD-1`…`OD-9` set, which remains
undecided. It makes **no** claim of cryptographic owner attestation:
`TAMPER_PROOF_OWNER_SIGNATURE` is not made and must never be made; the supported claim is exactly
`DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`, on the reasoning already fixed in §9.7 lines
703–708 (`commit.gpgsign=true` configured with recent commits unsigned; `gpg.ssh.allowedSignersFile`
unconfigured; commit identity does not separate actors).

---

## 8. State reconciliation — stale versus still true, and the exact appends

Source of truth re-derived from the current bytes of `docs/gates/gate0/COORDINATOR_STATE.md` (185 lines,
blob `657b2e6cb469852c3f875a1656df1129efad8eee` at my HEAD; the spec pins no blob for it).

### 8.1 Still true (must NOT be contradicted)

| Claim | Line(s) | Status |
|---|---|---|
| maturity `M3_SYNTHETIC_READY` | 25, 37–45, 105 | **TRUE** — value current; the currency claim is already qualified "correct value, stale provenance" |
| Stage B = `NEEDS_WORK` | 46, 50, 72, 86, 105 | **TRUE** |
| `C12 = NOT_OBSERVED` | 50, 72, 86, 105 | **TRUE** |
| `LIVE_V3_PROBE = NOT_EXECUTED` | 50, 71, 86, 104 | **TRUE** |
| no Stage-B `CERTIFIED_CANDIDATE_SHA`; no Gate promotion | 50, 72, 86, 105 | **TRUE** |
| canonical `main` / `origin/main` unmodified at `e551bec3…` | 122 | **TRUE** |
| the surface carries **no** full 64-hex digest | 163, 182 | **TRUE** (`grep -nEo '[0-9a-f]{64}'` → no match); **must remain true after the append** |
| Generation A terminal at `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` | 27, 86 | **TRUE** |
| recovery design = `…REMEDIATION_READY_FOR_RECERTIFICATION` / `NOT_CERTIFIED`, owner approval pending | 98–100 | **TRUE** |
| "all nine owner decisions `OD-1`…`OD-9` remain undecided — none is taken, decided or pre-empted here" | 102 | **TRUE as a statement about the recovery-design surface.** It does not say anything about the evidence-DAG design surface, which is the gap |

### 8.2 Stale or incomplete

| # | Item | Nature |
|---|---|---|
| S1 | **No reference at all** to the evidence-DAG runs, the revision-1 spec failure, the revision-2 spec, its `NOT_READY` closeout, the architecture authority `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`, or the A′ selection | **material omission** — the surface a fresh session reads first cannot recover this turn's actual state. This is the core of `MB-12`'s state half |
| S2 | L102's undecided-rulings clause does not distinguish surfaces, while the frozen spec §2 applies seven codes as decided | **incomplete, not false** → append a scoped annotation; never rewrite L102 |
| S3 | L84 "Implementation is NOT AUTHORIZED" is superseded for the v3 pre-live scope by L51/L85, and says nothing about the evidence-DAG design | **partially stale**; the evidence-DAG half (`IMPLEMENTATION_AUTHORIZED=NO`) is missing |
| S4 | L36 records an absolute local worktree path (value not transcribed here) | pre-existing; disclosed style pattern. **A new append must not add another** |
| S5 | A′ architecture selection exists in repository authority but is **not** a Gate-0 architecture change; nothing states that | **omission with a correctness consequence**: a reader could mistake A′ for a change to the approved Gate-0 contract or to C² rev-6 |
| S6 | The design ruling's home (`docs/gates/gate0/rulings/`) is not named on the surface | **omission** — the surface cannot point a fresh session at the new authority |

### 8.3 Exact forward-append / correction obligations (append-only; insertions/annotations only)

- **A1.** Append a new dated reconciliation bullet recording: the run id; the spec path + blob + sha256 + line
  count (**abbreviated forms, or a pointer to the owning ledger § — no full 64-hex inlined**, per the L163/L182
  clauses and the `MB-1` defect class the surface itself documents); the terminal verdict token
  `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY`; the architecture-authority path and the **A′ design
  selection**; and `IMPLEMENTATION_AUTHORIZED = NO`.
- **A2.** Append a **scoped annotation** (not an edit) at/after L102: the codes `OD-1(a)`, `OD-4`, `OD-6`,
  `OD-8`, `OD-9`, `OD-C1`, `OPEN-B2` are now recorded as **design-scope rulings for the recovery-evidence DAG
  design** at `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`; this append does
  **not** take, decide or pre-empt the nine recovery-design `OD-1`…`OD-9` decisions, which remain undecided;
  and the two `OD-1`s are **homonymous across two surfaces** and must not be merged (state both texts
  explicitly, and state that `OD-C1` / `OPEN-B2` were *proposed* in their originating lane memos before this
  turn recorded them as design decisions).
- **A3.** Append the unchanged invariate set this turn did **not** move: `LIVE_V3_PROBE = NOT_EXECUTED`;
  `C12 = NOT_OBSERVED`; Stage B `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no Gate promotion; no Stage-B
  `CERTIFIED_CANDIDATE_SHA`; canonical `main` unchanged.
- **A4.** Append that the evidence-DAG design authorises nothing (no implementation, plan, probe, build, sign,
  promotion), that the revision-2 spec is `NOT_READY` and no plan may be written against it, and that the new
  **design-ruling record** and the remediated spec are the artifacts a future turn cites. Correct the L84
  clause by annotation, not by rewrite.
- **A5.** Append the **scope line** for A′: A′ is a *design* selection from the architecture authority for the
  privacy-reduced build-output evidence projection only; it does not modify C² rev-6, the rev-9 plan, the
  approved Gate-0 implementation specification, maturity, or any authorization boundary.
- **A6.** If — and only if — this remediation turn's record also decides any of the nine recovery-design
  decisions, record each one explicitly on the surface; otherwise L102 stands untouched. Do **not** claim the
  nine are decided merely because the seven design-scope codes are recorded.

**History-preserving rule, confirmed and to be honoured.** No pre-existing line is rewritten; insertions and
annotations only; **0 deletions**; the "59/59 at base, 0 missing" style of verification is repeated for the new
base; and the surface remains **free of any 64-hex digest** (`grep -nEo '[0-9a-f]{64}'` → no match after the
edit). Per `STATE_MAINTENANCE_PROTOCOL.md` §2 an execution controller "SHOULD NOT normally update" the global
state surface as part of its own success claim; the surface's own L169–L182 pattern therefore applies — the
append must be made by an **exclusive-ownership lane that is not the author of the evidence-DAG spec**, or, if
that cannot be arranged, the append must carry the same explicit `NOT_CERTIFIED` / self-attestation
disclosure the surface already uses. Note also: the §3 update triggers (maturity/disposition change,
authorization change, terminal Issue result) do **not** fire here — no maturity, disposition or authorization
changed — so this append is required by this remediation's own item (iii) and by the `MB-12` provenance defect,
not by `STATE_MAINTENANCE_PROTOCOL` §3.

---

## 9. Verifier authority versus `S3` echo — the exact rule

The rule the narrowed spec must state, and the reason it must be a predicate and not a sentence:

> **A governing spec blob identity, plan blob identity, design-ruling identity, and any repository state read
> by a predicate MUST be resolved by the verifier directly from repository authority** — the object database at
> the evaluation point, or a durable ref — **and MUST NOT be taken from, defaulted from, or overridden by any
> producer-authored artifact.** `S3` **may only ECHO** such a value for provenance. The echo is compared for
> **equality** against the verifier's own resolution, and **any mismatch fails closed**. `S3` never elects,
> selects, parameterizes or disables a security-relevant value.

Consequences and minimum corrections:
1. **`S3`'s spec/plan blob fields lose their policy role** under OD-1(a)-only (the comparison that consumed
   them, `OWNER_RULING_INAPPLICABLE`, drops). If they are retained as provenance, they are echoes under the
   rule above. This does not alter A′.
2. **`generation_identity`** is already verifier-derived with `S3` as an echo (`P6`), and `P6` already fails
   closed on mismatch and on reuse. **But all four `P6` inputs are unbound** — `base_controller_commit`,
   `applicable_spec_blob`, `applicable_plan_blob`, `generation_ordinal` — and `P6`'s stage column (`N2`)
   contradicts its own body ("recomputes it **before `N1`**"). Minimum: state that all four are verifier-resolved
   from repository authority, that `generation_ordinal` is the verifier's own count over committed manifests,
   and make the stage column consistent.
3. **B1's constant** is already normative and never echo-derived (§9.7 lines 696–698); the rule adds nothing
   there, and `P11` stays as is.
4. **The design-ruling identity** must be resolved from repository authority by path/blob/commit and must never
   be supplied by a generation artifact; §7.3's line states the corresponding prohibition on the runtime side.
5. **Minimum instrument.** `P3`'s echo-agreement role disappears with `P3`. The surviving echo-equality
   requirement must therefore be folded into `P6` (identity echo) and, if any spec/plan echo is retained, into
   a named predicate with a named code — otherwise the rule is prose and the `MB-4`/`I-12` class recurs. This is
   a second reason the recommended narrowed verification count is 27 rather than 26.

---

## 10. Conflict check against frozen higher authority

**Method.** `git grep` against the pinned object ids, restricted to the whole tree of each authority blob.

```
$ git grep -n -E "OD-1|supersession|supersede" f6b89017f61ffc5dce4e6b1f2fe9929b268b353f -- .
[no output]   exit=1                       # plan rev-9: ZERO occurrences of any of the three patterns

$ git grep -n -E "OD-1|supersession|supersede" f0d070f6e34ca107c03c8cfd35b79b246110f4a0 -- .
f0d070f6…:94:### 3.1 Historical authority vs prospective supersession
f0d070f6…:1178:Package 1+ wording that describes source identity as "widening C1's claim" is superseded by this
```

**Result: the conflict is ABSENT.** Neither frozen higher authority explicitly requires the current
specification to support `OD-1(b)`.
- **Plan rev-9** (`f6b89017…`) contains **no occurrence** of `OD-1`, `supersession` or `supersede` anywhere in
  its tree. It cannot require the branch.
- **C² rev-6** (`f0d070f6…`) contains exactly two occurrences, neither of which is a requirement for an
  `OD-1(b)`-style branch: line 94 is the heading "Historical authority vs prospective supersession", whose body
  (§3.1) tabulates **which documents remain authority** — document supersession, not a ruling-branch
  mechanism; line 1178 states that Package 1+ wording about source identity "is superseded by this" document —
  again document-level supersession.
- **Positive support for the narrowing, not merely absence of conflict.** C² rev-6 §28 (read at
  `f0d070f6…`) requires, in its own words, "a **byte-identical rendered entitlement policy**, produced by the
  unchanged renderer, which takes no mode input" and "**no outgoing or incoming network entitlement
  widening**", and §15.3's `N20` row makes a documented network-exception entitlement a security failure.
  OD-1(a)-only keeps B1 (the byte-exact anti-widening predicate) mandatory and unconditional, which is the
  reading most directly aligned with §28; a **superseded** baseline is precisely the state §28 does not
  contemplate. `P13`'s key-closure control remains as the separate, branch-independent control. So the
  narrowing moves the design **toward** C² rev-6, not away from it.

---

## 11. Findings register — minimum correction and A′ impact

`A′?` flags whether the correction would alter the A′ architecture as opposed to local spec / provenance /
record-honesty text.

| ID | Finding (re-derived) | Minimum correction | A′? |
|---|---|---|---|
| **RA-1** | `MB-3`: `generation_applicability` is `Required = yes` and read by no predicate; `I-12` false; `V-14` is name-existence-only and cannot detect it | Delete the field with the branch layer (narrowing); give `I-12` a real instrument (`V-14` must resolve the named predicate's **text** against the field, or check a closed field→consumer table) | NO |
| **RA-2** | `I-12` class is wider: `S3.execution_mode` and `S3.target_safety_validation_ref` are read by no predicate and are outside `V-14`'s table by construction | Bind each to a named predicate, or explicitly justify each under a cited §11.1 clause | NO |
| **RA-3** | `MB-4`: the binding comparison `ruling.applicable_spec/plan == S3`'s **producer-authored** blobs (§12.1 line 820) elects `od_1_reading`; no predicate binds `S3` to verifier-derived values; `P6`'s derived identity is compared with nothing | Prefer **removal** of the branch (no channel by construction); if any spec/plan echo survives, apply §9's rule with a named predicate and code | NO |
| **RA-4** | `MB-12`: the applied rulings' only home is a run-ledger prose section, which §9.1 lists as **rejected**; spec §2 line 94's own no-prose-ruling rule is thereby violated | Land the design-ruling record at the §9.1 path (§7); demote §2's table to a pointer | NO |
| **RA-5** | `MB-12` strengthening: `OD-C1` and `OPEN-B2` are recorded in their originating memos as **proposed / not decided**; `OD-1`/`OD-4`/`OD-6`/`OD-8`/`OD-9` belong to the recovery design's **undecided** set. §2 applies all seven as decided | The record must state, per code, whether it is a first-time design-scope decision or a republication, and must not merge surfaces | NO |
| **RA-6** | The line-93/94 grep claim is **false at HEAD** (34 occurrences / 31 lines / 9 files) and false under its literal form even at write time; true only under a substituted command against `edfbd67…` | Delete the sentence and the ledger's "0 tracked hits"; replace with an evaluable statement | NO |
| **RA-7** | §9.1 asserts creating `docs/gates/gate0/rulings/` "is a Tier-1 prerequisite (§13.2)" — **no §13.2 row creates it**; the six rows that mention a ruling are the rows the narrowing deletes | Correct the citation; classify the home's existence as a `DOCUMENT_CHECK`/`MACHINE_AVAILABLE_NOW` resolvability check, not a Tier-1 gate row | NO |
| **RA-8** | Homonymy: two different decision texts share `OD-1(a)` (recovery design §10 line 1041 vs spec §2 line 79) | Cite the evidence-DAG reading under a non-homonymous token; name both surfaces in the record | NO |
| **RA-9** | §1.1 rows 5 and 6 and §2's ruling table describe and apply machinery the narrowing deletes | Annotate as superseded, or drop; keep one non-normative pointer to the frozen rev-2 blob | NO |
| **RA-10** | Narrowing consequences: counts 14→12 nodes, 38→33 edges, 7→3 non-edges, 26→20 predicates, 33→22 codes, 23→17 `N8` rows, 28→26 checks, `I-6` dropped (12→11); rank groups stay 10; stages/sub-stages stay 9/5; §9.2 13 rows → 5 + 3 re-purposed | Apply the table in §6.2 **atomically**, including §3.2, §16 and every `V`-row that counts; consider the optional +1 branch-absence check (26→27) | NO |
| **RA-11** | `COORDINATOR_STATE.md` has no reference to this design line at all; L102's undecided clause is surface-scoped but reads as global | Apply appends A1–A6 (§8.3), append-only, with no 64-hex digest inlined and an independent-ownership or explicit self-attestation disclosure | NO |
| **RA-12** | `P6`'s four derivation inputs are unbound and its stage column (`N2`) contradicts its body ("before `N1`") | Bind all four to repository authority; make the stage column consistent | NO |
| **RA-13** | `I-12` has no instrument anywhere, and `MB-2`-class stale counts are a known recurring failure in this document family | State the count **once** in §3.2 and reference it from §16 and every `V`-row, rather than repeating literals | NO |

**No finding in my scope alters A′.** The narrowest statement: every correction above changes a field, a
vocabulary, a predicate, a code, a table row, a count, a home, or a sentence — none changes the identity of the
measurement subject (`S9`/commit `B`), the byte-exactness of B1, the `S8` derivation, `P13`, the projection's
retained/elided classes, the reference-class model, the retention rule, or the additive chain that together
constitute A′.

---

## 12. Disagreements with the certifier memos, with evidence

1. **`MB-7` / the grep claim — I disagree with CR1, and partly with CR3/CR4's framing.** CR1-41 (`:112`)
   records it "PASS at `edfbd67`" and `NON_BLOCKING`; CR3 `PV-1` and CR4 `CR4-F5` record it `FALSIFIED` /
   `MATERIAL_BLOCKER` at 14 hits. Both are describing different commands. My re-derivation: the written command
   is `grep -rn GENERATION_SCOPED_ONLY .` and the written anchor is "at this base". At my HEAD that command
   yields **31 lines / 9 files / 34 occurrences, exit 0**; at the declared base commit `edfbd67…` a
   *substituted* `git grep` yields **0, exit 1**; at the freeze commit the *substituted* command yields
   **14**. The decisive point neither side states: **under its literal form the claim was false when written**,
   because line 85 of the same file introduced the token. So it is neither a clean PASS nor a simple
   base-drift artefact — it is **not evaluable as written**, which is the same defect class as the
   predecessor's false recorded `PASS`. I keep it as material (record honesty), with that reasoning.
2. **`MB-12` / provenance — I disagree with CR1 and CR2's "acceptable with a recorded residual".** CR2 §4.1
   (`:126–130`) and CR1 (`:112`) treat the ledger as an acceptable interim design-ruling home because the
   limitation is self-disclosed. My evidence says the defect is *stronger* than disclosed: `OD-C1` and
   `OPEN-B2` are recorded in their **originating** memos as **proposed, not decided** (`LANE-C-…:583`, `:604`;
   `LANE-B-…:756`), and the other five belong to a *different* surface's undecided set. So the disclosure is
   not merely "the home is prose"; the spec applies *proposals and undecided items* as decided. I side with
   CR3/CR4 on materiality, and add the proposal/proposal-source evidence they did not cite.
3. **`MB-3` / `MB-4` — I agree with CR2's substance and add scope.** CR2's `D1`/`D3` (`:100`, `:102`) are
   correct and I reproduced them. I add: (a) the field is bypassed not just unread — `OWNER_RULING_INAPPLICABLE`
   is *defined without it*; (b) `S3.execution_mode` and `S3.target_safety_validation_ref` are the same defect in
   a surface `V-14` cannot see; (c) I disagree with CR2's implicit framing that the false grep claim is
   `NON_BLOCKING` `G5` (`:116`) — it is the same instrument class as `MB-3`, because both are checks that
   cannot fail on the defect they name.
4. **`I-12` versus `V-14`.** CR2 `D2` (`:101`) calls `V-14`'s weakness `NON_BLOCKING`. I classify it
   `MATERIAL` in combination with `RA-1`, because `V-14` is the **only** instrument for the whole
   unbound-normative-field class, and §16 lines 1083–1084 explicitly claims that class was fixed by this
   document's tabular approach. An instrument that structurally cannot detect the defect class it exists for is
   not a non-blocking comment.
5. **No certifier checked §9.1's "Tier-1 prerequisite (§13.2)" claim** (`RA-7`) or the C² blob-identity
   dualism (`f0d070f6…` full-file vs `2869bae5…` semantic) in the authority statement. Both are independent
   additions from this lane.

---

## 13. `NOT_OBSERVED` register

| # | Not observed | Why it matters |
|---|---|---|
| N-1 | Any runtime execution of any predicate, resolver, generation, or gate row. No runtime `PASS` is claimed anywhere in this memo | All findings are document-level/static, as the subject is a design draft |
| N-2 | Any generated `S5`/`S6` artifact, any instance of the §9.1 authority path, any design-ruling record | `RA-1`/`RA-3` are findings about the specified algorithm; no fixture can exhibit them |
| N-3 | The `OD-1(b)` path as executed behaviour | `RA-10`'s (b)-only classification is a static reading of the frozen text |
| N-4 | `docs/gates/gate0/rulings/` existing, or containing anything | §9.1's precondition and `RA-7`'s classification are read from the frozen text plus `ls docs/gates/gate0/` → `COORDINATOR_STATE.md` only |
| N-5 | Independent re-measurement of the §7.3/§7.4/§7.5 fixture byte figures, the CDHash, the 768-byte slice, the superblob EOF/zero-pad facts, or the 206/209-file and 8,011,923/8,300,425-byte denominators | `MB-1`, `MB-5`, `MB-6`, `MB-8`, `MB-9`, `MB-10` are outside my assigned scope and were not re-measured here; they remain as recorded by CR3/CR4 and the closeout |
| N-6 | The full content of `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` (revision-1 failure record) | referenced only; not read in full by this lane |
| N-7 | Whether the untracked `.rules`/`.stage-b-build`-class local directories contain anything relevant | outside this lane's read scope; not touched |
| N-8 | My parent session's effective model/reasoning | only my **own** descriptor was read (§14) |
| N-9 | Whether a *second* independent fixture reproduces the payload→`S8` transform | stated by the frozen spec itself as `NON_LOAD_BEARING` and unverified; not my scope |
| N-10 | The `OD-1`…`OD-9` texts of the recovery design beyond `OD-1`/`OD-3` (read for the homonymy check) and the closeout's list | only the span needed to establish surface identity was read |
| N-11 | Whether an owner-authored instruction for this design line exists in any tracked artifact | **`NOT_OBSERVED`** — no such artifact was found; this is exactly the `MB-12` condition, and the record I specify in §7 is what would make it `OBSERVED` |

---

## 14. Model / reasoning verification — VERIFIED EFFECTIVE (own session descriptor)

Read from my own DSH session-cache record
`<user-home>/.dsh/storages/session_projcache/sessions/4ef482c6-8660-4321-b916-b5a4a0205e9e.json`:

```
record.rows.subagent.val.identity            = {"mode":"continuable","label":"RA authority/ruling/state lane"}
record.rows.modelSelection.val.lastUsed      = {"provider":"deepseek-official",
                                                "model":"deepseek-flash",
                                                "reasoningEffort":"high"}
```

The same session id and label appear as a child entry in the parent session's `subagentCatalog`
(`childId = 4ef482c6-…`, `mode = continuable`, `label = "RA authority/ruling/state lane"`), confirming the
record is mine and not another lane's. Cross-checked against `<user-home>/.dsh/settings.yaml`
`agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`.

**Effective = intended = required:** `deepseek-official` / `deepseek-flash` / reasoning **`high`**.
`MODEL_VERIFICATION_BLOCKED` is not applicable. The descriptor's `cwd` field contains an absolute local path
whose home prefix is deliberately not transcribed (recorded as `<repo-root>`).

---

## 15. Non-activity attestation

No implementation, implementation plan, build, signing, `codesign` invocation or mutation, `swift build`, live
probe, network/provider call, model download, dependency install, protected/archive/scored-media access, Gate
promotion, or destructive Git operation was performed. No `reset`, `clean`, `rebase`, history rewrite, stash or
force-push; no push of any kind. No nested delegation. `writing-plans` was not loaded or invoked. Only two
write operations occurred: creating this memo's parent directory, and writing this memo. All other commands
were read-only (`git rev-parse`, `git hash-object`, `git cat-file`, `git grep`, `grep`, `wc`, `ls`, `sed`,
`python3` over already-read text and over my own session-cache JSON).

No concrete local username or home-directory prefix is transcribed into this memo. The two path fields in the
§1 preflight block are abbreviated to `<repo-root>` / `<repo-root>-lanes/RA` for exactly that reason, and the
session-cache path in §14 is written with `<user-home>`. No personal signing value — certificate common name,
email address, personal name, or team-identifier string — is transcribed anywhere in this memo.

---

## 16. Verdict

**`RA_COMPLETE`.**

`MB-3` confirmed and broadened; `MB-4` confirmed with the exact binding comparison
(`ruling.applicable_spec/plan` vs `S3`'s producer-authored blobs → `OWNER_RULING_INAPPLICABLE` →
`od_1_reading`) and a ten-row producer-variability table; `MB-12` confirmed with two independent additions
(proposal-vs-decision provenance, and the false-at-write-time grep claim) and with the §9.1 rejected-homes
violation re-derived from the frozen bytes. The YAGNI narrowing to `OD-1(a)`-only is specified place by place
with mechanically re-derived counts (14→12, 38→33, 7→3, 26→20, 33→22, 23→17, 28→26; ranks 10→10; invariants
12→11), the design-ruling record's lawful shape is derived from `CANONICAL_CONTRACTS.md` §5 including the
honest limit that a design ruling is **not** a §5 egress policy decision, the state reconciliation is given as
append-only obligations A1–A6, the verifier-authority-versus-`S3`-echo rule is stated as a fail-closed
predicate requirement, and the higher-authority conflict check is **absent** (plan rev-9: 0 occurrences of
`OD-1`/`supersession`/`supersede`; C² rev-6: 2 document-level occurrences, with §28 positively supporting
OD-1(a)-only). **No correction in my scope alters A′.**
