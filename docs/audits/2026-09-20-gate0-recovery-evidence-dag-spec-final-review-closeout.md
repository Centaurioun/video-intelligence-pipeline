# Gate-0 Recovery Evidence-DAG Spec — Final Review Closeout

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-final-review`
**Ledger:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/ledger.md`
**Lane memos:** `…/lanes/FR1-graph-ordinal-chronology.md`, `…/FR2-owner-ruling-authority-b1.md`,
`…/FR3-security-verifier-independence.md`, `…/FR4-privacy-completeness-record-honesty.md`

---

## Disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED`**

Four independent high lanes reviewed the remediated 774-line spec from the same frozen bytes. All
four returned `BLOCKED`. The parent independently reproduced every material blocker. One material
blocker is sufficient to fail this review; eighteen were confirmed.

No remediation was performed in this turn. The specification was not edited. Planning was not
invoked.

## Subject

```
SPEC_PATH    docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB    33278b3b60f2a918cf8143a41503a16d08d0e675     MATCH
SPEC_SHA256  ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42   MATCH
SPEC_LINES   774                                          MATCH
SPEC_MODIFIED  NO      (byte-identical before, during and after the wave)
FROZEN_BASE  865bc9fd778ff554a3c7c16b0ec28027627f7dae
CANONICAL_MAIN e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  UNCHANGED
```

## Lane verdicts

| Lane | Scope | Verdict | Memo commit |
|---|---|---|---|
| FR1 | graph / ordinal / chronology | `FR1_BLOCKED` | `6042eab` |
| FR2 | owner-ruling / authority / B1 | `FR2_BLOCKED` | `4c99654` |
| FR3 | security / verifier-independence / execution gate | `FR3_BLOCKED` | `271e372` |
| FR4 | privacy / completeness / record-honesty | `FR4_BLOCKED` | `f1b365e` |

All four lanes ran `deepseek-flash` with reasoning `high` (verified by the parent from DSH runtime
metadata). Each lane wrote exactly one memo, ran no git write command, and used no nested delegation.

## Material blockers (exact, classified)

The full evidence table with spec line numbers is ledger §7. Eighteen parent-adjudicated groups; the
two decisive classes are the ordinal proof and the owner-ruling resolution model.

1. `P-MB-1` **LOCAL** — `I-1` unsatisfiable for `S1`/`S2`/`S3`: same-ordinal nodes are declared
   mutually independent (L199, L206–209) while `S2` is rendered from `S1` (L160) and consumes `S3`'s
   recorded output-root value (L93, L195); `V-4`/`V-5` cannot return "zero violations".
2. `P-MB-2` **LOCAL** — second same-ordinal edge `S6 → S5` via `supersedes` (L199, L409, L456–457).
3. `P-MB-3` **LOCAL** — `V-4` not mechanically evaluable (28 of 41 consumer entries name things with
   no ordinal) and blind to the two edges that matter; `MC-5` false-`PASS` class.
4. `P-MB-4` **LOCAL** — `→` used in two opposite senses (defined at L200; reversed at L224/L237/L338).
5. `P-MB-5` **LOCAL** — `S7`'s commit SHA has no resolvable home: `P11`/§7.4 have no commit-object arm
   (L288, L347–358), and `S7`'s own consumer cell omits `S10` (L97).
6. `P-MB-6` **LOCAL** — no candidate-identity/dedup rule and no multi-ruling precedence; `P1`'s
   "exactly one admissible candidate" is unsatisfiable, so `OD-1(b)` is unreachable (L278, L421–425).
7. `P-MB-7` **LOCAL** — the "no valid ruling" default has no representable lifecycle; `N1`'s
   fail-closed column contradicts `P2`/§9.4's continue-and-apply-B1 (L112, L159, L279, L446–450).
8. `P-MB-8` **LOCAL** — `STANDING` simultaneously admitted by `P1`(ii) and forbidden by §9.8.
9. `P-MB-9` **LOCAL** — zero candidates owned by two codes; `OWNER_RULING_NOT_PRIOR` and
   `OWNER_RULING_SCOPE_MISMATCH` are dead under `P1`'s own filters.
10. `P-MB-10` **LOCAL** — `P16`'s permitted entitlement-key constant is never declared, so
    `OD-1(b)`'s mandatory value-level anti-widening control is uncomputable.
11. `P-MB-11` **LOCAL** — owner-authored `baseline_value` is nominally consumed by `P8`, which
    compares the literal constant; nothing binds them.
12. `P-MB-12` **LOCAL** — `MACHINE` vs `MACHINE (Tier-1)` labels are dishonest/inconsistent; `P7`
    uses an undefined third label; `V-11` is unsatisfiable (`P17`, `P19`).
13. `P-MB-13` **LOCAL** — `N8`/§12.2 is incomplete and direction-blind: prerequisite #10 is
    unnecessary coupling for a generation-scoped ruling; `P10`/`P18` have no prerequisite row;
    `TARGET_SAFETY_NOT_VALIDATED` has no producer or predicate.
14. **`P-MB-14` `ARCHITECTURAL_DEFECT`** — `P9` cannot bind `S8`/`S9` to the artifact produced by
    `N4`: no node or retained home carries the built/signed bundle's identity, and the spec defers
    that durable home to `OD-9`/`R10` (§14.2). `S9`'s clause is self-referential; §7.2 re-reads only
    anchored inputs; §12.2 #3 cannot detect the swap; §9.7 overclaims.
15. `P-MB-15` **LOCAL** — §10.3's ledger loophole: forbids any raw-discovery digest in any tracked
    artifact, then permits the (tracked) generation ledger to record one.
16. `P-MB-16` **LOCAL** — §10.4 retains the designated-requirement form (which can embed the leaf CN)
    and the team identifier while the same subsection forbids them.
17. `P-MB-17` **LOCAL** — residual `I-10`/`V-10` violations (`generation_applicability`,
    `decision_time`, `baseline_value`, `supersedes`/`superseded_by`, `superseded_value`,
    `owner_visible_delta`); `P17` uncoded; `S6`'s home/discrimination unspecified; producer-chosen
    generation identity remains an election channel.
18. `P-MB-18` **LOCAL** — verification-instrument and record-honesty overclaims (`V-12` has no
    instrument; `V-14`–`V-16` are not static checks; §2.2 L74 still assigns the sub-stages to `N8`).

**An `ARCHITECTURAL_DEFECT` exists: `P-MB-14`.** It is stated explicitly as required.

## Prior-review closure (U-1 … U-19)

`U1_TO_U19_CLOSURE = NOT_CONFIRMED`. Ten confirmed closed (`U-2`, `U-4`, `U-5`, `U-7`, `U-8`,
`U-9`, `U-13`, `U-14`, `U-18`, `U-19`); **nine NOT closed** (`U-1`, `U-3`, `U-6`, `U-10`, `U-11`,
`U-12`, `U-15`, `U-16`, `U-17`). The prior coordinator's statement that all 19 accepted blockers were
fixed is falsified for those nine.

## Why this is a failure and not a request for architecture reconsideration

The disposition vocabulary for this turn is exactly two labels; only
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED` applies. The failure is **not** a claim that
Option B′ is the wrong direction: the DAG's core shape, the additive-package rule, the anchor byte
equality, the byte/semantic discipline, the `C-2` sub-order, and the privacy intent were all
independently confirmed sound, and most blockers are local. The failure is that the remediated text
was never independently re-reviewed, and it does not survive that review: its central ordinal proof
is falsified by its own render model, its owner-ruling resolver is not implementable as written, its
verifier-measurement binding has no identity-bearing home, and several of its own closure checks
(`V-4`, `V-10`, `V-11`, `V-13`) would record a false `PASS` — the exact `MC-5` class the
specification exists to eliminate.

## Next step

A future turn may remediate the eighteen groups and re-review the resulting text from a new frozen
base. **No plan may be written against this revision.** Planning happens only in a fresh subsequent
turn, after a passing re-review, and is not authorized here.

## End-of-turn synchronization

| Item | Observed |
|---|---|
| Review commits | `6042eab` `4c99654` `271e372` `f1b365e` `447e680`; then this ledger/sync amendment |
| Push | non-force `controller/gate0/portfolio-v1`; pre-push ancestry `FAST_FORWARD_SAFE` |
| Controller state | local `HEAD` == `origin/controller/gate0/portfolio-v1` → `CONTROLLER_SYNCED` |
| Canonical `main` | local == `origin/main` == `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` → `MAIN_UNCHANGED_AND_SYNCED` |
| Verifier | secret scan `PASS` in both pre-push and `--require-pushed` runs; 3 pre-existing, unrelated `FAIL`s unchanged |
| `END_SYNC_STATUS` | `SYNCED` |

## Non-blocking comments

- §3.1's `S13` consumer ("the retention and audit surface") is not a predicate or a governed boundary
  check as `V-7` requires.
- §4.2's `S10` "may digest" list omits the `S5`/`S6` and `S7` relations that §3.1/§9.4 require.
- The prior ledger cites the set-difference instrument as `V-18`; the final spec numbers it `V-17`.
- `V-16` should be conditioned on an `S5`/`S6` instance existing.
- §8 contains the typo "Scrarch bytes".
- `TARGET_SAFETY_NOT_VALIDATED` should either gain a producer/predicate or be removed.
