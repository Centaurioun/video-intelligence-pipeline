# Gate-0 Recovery Evidence-DAG — Spec Revision 2 Closeout

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Ledger:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`
**Certifier memos:** `…/lanes/CR1-graph-chronology-commit-topology.md`,
`CR2-authority-ruling-b1-allowlist.md`, `CR3-security-seal-s8-tier1.md`,
`CR4-privacy-vocabulary-completeness.md`
**Draft-wave memos:** `…/lanes/LANE-A-…` … `LANE-E-…` (five files)

---

## Disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY`**

Four independent high-reasoning lanes certified the frozen revision-2 candidate from the same commit and
blob. **All four returned `BLOCKED`.** The parent's independent verification, run from the same battery
before reading the certifier memos, also fails. Thirteen deduplicated material blockers are confirmed.

No remediation was performed after the certification wave. The specification was not edited after the
freeze. Planning was not invoked.

The architecture itself is **not** implicated: no certifier found A′ impossible, and the A′ build-output
seal, the rank model, the reference-class model and the failure-vocabulary closure were all independently
re-derived as sound. `GATE0_RECOVERY_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED` therefore does
**not** apply.

## Subject

```
SPEC_PATH     docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB     1c0bc3e95ceee06935f35fae407ea01389ca9550     (all four lanes MATCH)
SPEC_SHA256   37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43   (MATCH)
SPEC_LINES    1099                                        (MATCH)
SPEC_MODIFIED NO     (byte-identical before, during and after the wave)
FROZEN_COMMIT 01d479440fa303bfd9e663d732f36b369c65f00c
PREV_SUBJECT  33278b3b60f2a918cf8143a41503a16d08d0e675 / ffdfd853… / 774 lines (revision 1)
CANONICAL_MAIN e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  UNCHANGED
```

## Lane verdicts

| Lane | Scope | Verdict |
|---|---|---|
| `CR1` | graph / chronology / commit topology | `CR1_BLOCKED` |
| `CR2` | authority / ruling / B1 / allowlist | `CR2_BLOCKED` |
| `CR3` | security / `S9` seal / `P9` / `S8` / Tier-1 gate | `CR3_BLOCKED` |
| `CR4` | privacy / failure vocabulary / completeness / record honesty | `CR4_BLOCKED` |

All four ran `deepseek-official` / `deepseek-flash` / reasoning `high` (verified by the parent from each
lane's own DSH session descriptor). Each wrote exactly one memo, ran no git write, and used no nested
delegation.

## Material blockers (deduplicated, thirteen)

1. **`MB-1` privacy overclaim / self-contradiction.** §7.6 asserts the retained projection carries "no …
   team identifier", contradicting §11.4, §7.3 row 5, §7.4 Class I, §15.3 and the document's own
   prohibition that this exact claim "is false and must never be written". `P-MB-16`'s
   `STRUCTURALLY_ELIMINATED` status is not achieved, and no instrument tests the claim. *(CR2, CR3, CR4,
   parent.)*
2. **`MB-2` record honesty — stale verification counts.** §14 `V-8` expects **27** predicates where 26
   exist; `V-9` expects **34** codes where 33 exist. Both are `DOCUMENT_CHECK` rows whose stated method
   cannot produce their stated expected result, and `V-23`'s "zero violations" is self-falsified. The
   target-safety ablation (27→26 predicates, 34→33 codes) was applied everywhere except these two rows.
   *(All four lanes and the parent.)*
3. **`MB-3` unbound normative field.** §9.2 `generation_applicability` has no consuming predicate: `P1`
   never reads it and `OWNER_RULING_INAPPLICABLE` is defined without it, so the generation-admissibility
   filter lives only in §12.1 prose. `I-12` is false and `V-14` (name-existence only) cannot detect it.
   *(CR2.)*
4. **`MB-4` producer election survives.** The only operative applicability test compares
   `applicable_spec`/`applicable_plan` against `S3`'s **producer-authored** declared blobs; no predicate
   binds them to verifier-derived values, and `P6`'s verifier-derived identity is compared with nothing. A
   producer authoring `S3` can elect a pre-`S0` ruling's branch — the `MC-3`/`RC-C` class the revision
   claims closed. *(CR2.)*
5. **`MB-5` unrealizable identity home.** §7.5/§5 assign commit `B`'s tree SHA and every member blob id to
   "the seal manifest", but §7.3 row 8's `identity.json` omits both, and a member of `B`'s own tree cannot
   carry `B`'s tree SHA (no hash fixed point). *(CR3.)*
6. **`MB-6` load-bearing transform mislabelled.** The payload→`S8` transformation is classified
   `NON_LOAD_BEARING`, yet §7.4 Class I, §7.5 and `N8` row 22 all require deriving `S8` from the retained
   payload with no `codesign` re-execution. The transformation is load-bearing and its algorithm is not
   frozen. *(CR3.)*
7. **`MB-7` self-falsifying instrument.** The claim that `grep -rn GENERATION_SCOPED_ONLY .` returns "0
   hits at this base" is false: 14 tracked hits exist at the frozen base, including the asserting spec and
   ledger — the predecessor's false-`PASS` class recurring. *(CR3, CR4.)*
8. **`MB-8` measured-fact error.** §7.3 states "the superblob ends exactly at EOF"; measured, 13,216
   zero-pad bytes follow the superblob. It is the `LC_CODE_SIGNATURE` **region** (259,392 + 20,464) that
   ends at EOF. *(CR3.)*
9. **`MB-9` measured-fact error.** §7.3 row 4 states the retained superblob index carries each blob's
   **length**; measured, each 8-byte index entry carries only `(type, offset)`. *(CR3.)*
10. **`MB-10` stale measurements presented as current.** §7.3/§7.6 give **206** tracked files and
    **8,011,923** tracked bytes as "at this base"; at the freeze commit the values are **209** and
    **8,300,425**. Both are also said to be "recorded in the run ledger", where neither appears. *(CR3,
    CR4.)*
11. **`MB-11` non-deterministic completeness instrument.** `V-24`'s `F_source` is defined twice,
    incompatibly (spec §14 vs ledger §5's source list); the two readings give opposite results
    (`F_source \ D = 32` under the ledger definition), so the instrument is not deterministically runnable
    and the ledger's clean-partition claim is unsupported. *(CR4.)*
12. **`MB-12` authority provenance — split adjudication.** The applied owner rulings' only tracked home is
    a run-ledger prose section, which the spec's own §9.1 lists among **rejected** ruling homes;
    `COORDINATOR_STATE.md` still records `OD-1`…`OD-9` as undecided, and the ledger carries no
    `policy_decision_id` or digest. CR3 and CR4 call this material; CR1 and CR2 call it acceptable with a
    recorded residual. Recorded unresolved. *(CR3, CR4 material; CR1, CR2 residual.)*
13. **`MB-13` this turn's own privacy residual.** Local-user-path values appear in the `LANE-B` and
    `LANE-C` memos, while §15.3 discloses only *historical* occurrences and `V-20`'s scan domain excludes
    the class. The frozen spec text itself is clean (0 hits). The parent's ledger was amended at closeout
    to remove its own occurrence; the lane memos are preserved unmodified as evidence, so the exposure
    there is recorded and unresolved. *(CR4.)*

## Positive confirmations (independently re-derived by the lanes and the parent)

The §1 authority chain is exact 4/4 at both the base and the freeze commit. The 38-row edge table has **0
rank violations, 0 self/future edges and 0 duplicates**, and the 7 declared non-edges are exactly the
shared-rank pairs. `parent(S9)=S7`, `parent(S13)=S9` and all three additive hops are stated, including the
`S9`-modification-restored-in-`S13` case. Four reference classes are declared, a commit SHA is never
resolved as a file path, and `S7`'s and `B`'s commit-SHA homes are lawful. There is no backward
`S4 ⟸ S9` edge. The failure vocabulary closes **both ways** (26/26 predicates, 33/33 codes) with
`OWNER_RULING_ABSENT` = zero and `OWNER_RULING_AMBIGUOUS` > 1, and every removal carries a written
reachability argument. `STANDING` has no live admission. B1 is normative, unparameterizable, and evaluated
on the verifier-derived extraction. The §9.6 entitlement constants match the unchanged renderer and
`macos_stage_b_verdict.py` exactly (3 permitted / 4 prohibited). All six §13.3 repository claims
re-verified. All 26 Tier-1 predicates are gated, with **0 unguarded**. The target-safety impossibility is
independently confirmed, so **removing `TARGET_SAFETY_NOT_VALIDATED` is correct** (option B). §11.2's eight
`roots.*` keys, two dependency lists and write root match `scripts/stage-b-render-entitlements.py`
byte-exactly. The fixture measurements reproduce exactly: CDHash `7620baf7…`, `S8` = 768 B with sha256
`c6e5d058…`, all 16 code slots and special slots −1/−2/−3/−5/−7 bound, member sum 264,342 B, and the
claimed payload→`S8` transform reproduces byte-exactly. No `TAMPER_PROOF_OWNER_SIGNATURE`,
"separate ⇒ sound", or "the signature protects the bundle" claim survives.

## `P-MB-1`…`P-MB-18`

Sixteen of eighteen groups are addressed and their statuses confirmed by the certifier wave. **Two statuses
are overclaimed** and must be downgraded: **`P-MB-16`** (the §7.6 overclaim survives, so
`STRUCTURALLY_ELIMINATED` is not achieved) and **`P-MB-18`** (`V-8`/`V-9` are stale and `V-23`/`V-24` are
defective). The partition arithmetic (15/1/2/0 = 18) is correct and no group is closed by omission. Full
row-by-row table with the independent review result: ledger §5.

## Why this is a failure and not an architecture reconsideration

The failure is not a claim that A′, the rank model, the reference-class model or the failure vocabulary are
wrong. Independent certifiers re-derived each of those as sound, and the A′ build-output seal is
implementable as specified. The failure is that the frozen text still carries a privacy overclaim that
violates its own normative prohibition, two stale verification counts that falsify the record-honesty
check, an unconsumed normative field, an open producer-election channel, and several inaccurate measured
figures. Those are text and model defects, not architectural ones.

## Next step

A later, separately authorized turn may remediate the thirteen groups against the frozen blob
`1c0bc3e9…` and re-review the resulting text from a new frozen base. **No plan may be written against this
revision**, and writing-plans was not invoked. The remediation targets, in the certifiers' own words, are:
bind `generation_applicability` to a verifier-derived equality inside `P1`; bind `S3`'s declared spec/plan
blobs to a verifier-derived value; correct `V-8`/`V-9` to 26/33; repair the §7.6 team-identifier sentence;
give the seal an realizable tree-SHA/blob-id home; reclassify or freeze the payload→`S8` transform; correct
the `GENERATION_SCOPED_ONLY`, superblob-EOF, index-field and tracked-file/byte figures; give `V-24` one
deterministic `F_source`; and settle the owner-ruling provenance home and the line-budget statement.

## Non-blocking comments carried forward

`S13`'s commit SHA has no named recording home; §16 lists "five" tables where six are enumerated; §3.1's
"every node has ≥1 named consumer" is false for `S13`; `V-25`'s method text is the document's only
`TBD`/`TODO` self-hit; §3.1 says the renderer consumes the signing-identity policy where §11.2 correctly
says it does not; §7.3's two figures are said to be "recorded in the run ledger" but appear only in a lane
memo; the ledger's "187 blank separators" measures 186; and both the spec's §2.3 and the ledger cite a
non-existent "spec §2.3".

## Non-activity attestation

No implementation, implementation plan, build, signing, `codesign` mutation, `swift build`, live Stage-B
probe, provider/cloud activity, model download, dependency install, protected/archive/scored-media touch,
Gate promotion, destructive Git operation, force push, `git clean`, or hard reset was performed. Read-only
inspection of the preserved local Stage-B artifacts under `.stage-b-build/` was performed by the parent and
by the CR3 lane, which is permitted. No personal value (certificate common name, email address, personal
name, team identifier string) was transcribed into the specification or into any lane memo; local
user-path values appear only in the `LANE-B`/`LANE-C` memos as recorded in `MB-13`.

`CANONICAL_MAIN_CHANGED` **NO** · `C2_SPEC_CHANGED` **NO** · `REV9_PLAN_CHANGED` **NO** ·
`RUNTIME_CODE_CHANGED` **NO** · `COORDINATOR_STATE_CHANGED` **NO** · `WRITING_PLANS_INVOKED` **NO** ·
`IMPLEMENTATION_AUTHORIZED` **NO**.
