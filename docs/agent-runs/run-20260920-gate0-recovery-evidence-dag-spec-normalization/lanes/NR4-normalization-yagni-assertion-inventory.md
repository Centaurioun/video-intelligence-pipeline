# NR4 — Normalization / YAGNI Assertion Inventory

> **PRIVACY REDACTION (parent, post-lane).** One concrete local-user-path value in the effective-model
> provenance line below was replaced with the `<user-home>` placeholder after this memo was committed, to
> comply with the frozen candidate spec's §12.6 forward rule. Nothing else was changed; the memo's findings,
> verdicts, tallies and evidence are untouched. Recorded in the run ledger.

**Lane:** NR4 (document-normalization + YAGNI deletion judgement)
**Frozen base SHA:** `7a1f75d92df8e460745134fb5a178f6f07452078`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR4`
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, revision 3,
blob `7778b5cf57653e9eee1ec102031096c5d9446400`, 1251 lines — read in full.
**Effective model / reasoning (observed, not asserted):** `deepseek-official` / `deepseek-flash` /
`agentReasoningEffort: "high"`, read from the session descriptor record
(`{"type":"subagent/descriptor", ... "agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`)
in the DSH session store path for that session id (`<user-home>/.dsh/sessions/<session-dir>/14b97ef4-7537-4de3-a33b-481586e79a50/session.v3.jsonl.zstd`).
Matches the assigned `deepseek-flash` / reasoning `high`.
**MODE:** `REVIEW_ONLY`. **I edited no file other than this memo.** One `git add` + one `git commit` of
this one path on this branch; nothing pushed; no children spawned.

---

## 0. Method and pre-check

All commands were run by me in this worktree. The declared subject identity was verified before analysis:

```
$ git rev-parse HEAD
7a1f75d92df8e460745134fb5a178f6f07452078
$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1251 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
7778b5cf57653e9eee1ec102031096c5d9446400
```

**Derived-echo pre-check.** Before judging prose I mechanically counted every table the document claims in
§3.3, so that "stale literal" findings are separated from "stale prose-about-a-correct-literal" findings:

```
$ grep -c '^| \*\*N[0-8]\*\*'  <spec>   -> 9    (stages; §3.3 declares 9)
$ grep -c '^| `N4a`|`N4b`|`N6a`|`N6b`|`N6c`' <spec> -> 5   (sub-stages; §3.3 declares 5)
$ sed -n '976,1007p' <spec> | grep -c '^| `' -> 29          (codes; §3.3 declares 29)
$ grep -c '^| \*\*P[0-9]' <spec> -> 29                      (predicates; §3.3 declares 29)
$ grep -c '^| V-[0-9]' <spec> -> 21                         (checks; §3.3 declares 21)
$ sed -n '1052,1074p' <spec> | grep -c '^| [0-9]' -> 20     (gate rows; §3.3 declares 20)
$ sed -n '158,172p' <spec> | grep -c '^| `S' -> 12          (nodes; §3.3 declares 12)
$ sed -n '279,309p' <spec> | grep -cE '^\| [0-9]+ \|' -> 28 (edges; §3.3 declares 28)
$ sed -n '321,326p' <spec> | grep -cE '^\| [0-9]+ \|' -> 3  (non-edges; §3.3 declares 3)
```

**Every declared echo in §3.3 is numerically correct at this base.** No stale *number* survives. The
surviving defects are (a) stale *cross-references*, (b) prose that re-states a number or a closure with a
check that does not in fact check it, and (c) one over-broad completeness sentence. That distinction is the
whole point of this lane: the document has already been repaired numerically and is still defective in its
echoes.

External-authority counts used in §16.2 were verified read-only against the named documents:

```
$ grep -oE '\bP-MB-[0-9]+\b' <final-review closeout> | sort -u | wc -l
18            (matches §16.2's "exactly 18")
$ grep -oE '^\| \*\*TOTAL' -A0 <LANE-F-findings-matrix>
| **TOTAL (rows in this matrix)** | **227 rows** | ...
Row-count reconciliation: 7+16+8+...+33+12 = 227 ; 22+52+142+11 = 227  ✓
```

`MB-1`…`MB-13` is confirmed as the material-blocker range of the revision-2 closeout: that document names
`MB-1`…`MB-13` plus separate `MB-16`/`MB-18` items that §16.2 correctly does not admit.

---

## 1. Task 1 — Strong-prose assertion inventory

**Inclusion rule applied.** Every line below is a *live normative* sentence of this revision. Excluded, per
contract: (a) forbidding/ban statements whose function is to name a claim as false — these are recorded
only where the ban itself carries a completeness claim; (b) quoted historical defect text and dispositions
inside §1.1 and inside §13.1's "Removed/Added in this revision" paragraphs (§1.1 rows 1–15, lines 39–55;
lines 1008–1023) — these describe revision 2, not this document; (c) purely navigational prose; (d) `P*`
and `V*` table rows, which are the normative tables themselves and are not "prose re-stating a table".

`AUTHORITATIVE_SOURCE` names the table/table-id that owns the fact, or `NONE`. `MECHANICAL_CHECK` names the
`V-*` row that re-derives it from that table; `DOCUMENT_BASIS` names the in-document basis when no check
exists.

| ASSERTION_ID | LOCATION (section + line) | CLAIM (paraphrase) | AUTHORITATIVE_SOURCE | MECHANICAL_CHECK or DOCUMENT_BASIS | DISPOSITION |
|---|---|---|---|---|---|
| A-01 | §1.1 L9 | This revision is a coherent rewrite, not a patch set appended to the old text | NONE | `DOCUMENT_BASIS`: git diff shape | KEEP |
| A-02 | §1.1 row1 L41 | There is no branch selector, no supersession delta and no resolver choice | §2.2 L108–121; §6 `I-6` | `V-18` | KEEP |
| A-03 | §1.2 L59–65 | This spec does not authorize implementation or rewrite the four named authorities | §1 table L28–35; §14.1 | `DOCUMENT_BASIS`: §14.1; `V-21` for the byte-unchanged claim | KEEP |
| A-04 | §1.2 L64 | A′ is the only candidate satisfying all three principles of §2.1 | §2.1 L77–80 | `DOCUMENT_BASIS`: architecture authority, external | KEEP |
| A-05 | §2.1 L77 | The measurement subject is **never** selected by a producer-authored path or caller argument | `TABLE-EDGES`; `P6` | `V-4`/`V-5`; `P6` row | KEEP |
| A-06 | §2.1 L84–88 | The seal retains **only** the governed bytes and digests; "the exact signed bundle is retained" is false | `TABLE-NODES` row `S9`; §8.3; §8.7 | `P12`; `DOCUMENT_BASIS`: §8.3/§8.7 tables | KEEP |
| A-07 | §2.2 L108–113 | This revision deliberately carries **no** live `OD-1(b)` branch | §2.2 L114–115; §6 `I-6` | `V-18` | KEEP |
| A-08 | §2.2 L113 | **No** producer-authored field can disable, weaken or re-target B1 | `TABLE-PREDICATES` `P7`; §10.2 | `P7`; `V-18` | KEEP |
| A-09 | §2.2 L114–115 | **No** field carries `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or a `STANDING` token | §7.2/§7.3/§7.4/§12 field sets; §12.4 proof | `V-18`; §12.4 structural proof | KEEP |
| A-10 | §2.2 L129–132 | C² rev-6 requires the same signing-identity policy, bundle-identifier policy, designated-requirement form, byte-identical rendered entitlement policy from the unchanged renderer, and no network entitlement widening — all preserved by this revision (`§11.3`) | §9.7; §12.4 | `DOCUMENT_BASIS`: §9.7/§12.4 | **REWRITE** (stale cross-reference — see §5.6) |
| A-11 | §3.1 L154–156 | `S5`/`S6` are not defined by this revision | `TABLE-NODES` row set; §3.2 | `V-1`; `V-2` (conditional nodes = 0) | KEEP |
| A-12 | §3.1 L155 | **Every** node has exactly one creating stage, exactly one owner and at least one named consumer | `TABLE-NODES` | `V-12` (only *non-empty consumer cell*) | **REWRITE** (over-broad; storefront cell for `S13` is unnamed — see §5.1) |
| A-13 | §3.1 L173–175 | Digest homes are single-valued: `S1`…`S4` pinned by `S7`, digests in `S11`; `S8`/`S9`/`S11`/`S12` in `S10` | `TABLE-EDGES`; §4.2 | `V-4`; `P16` | KEEP |
| A-14 | §3.1 L175–178 | **No** path inside `S7`'s tree records `S7`'s own SHA, and none inside `B`'s tree records `B`'s own SHA or tree SHA | `TABLE-NODES` `S7`/`S9`/`S10` | `V-16` | KEEP |
| A-15 | §3.2 L182 | **All twelve** nodes of §3.1 are always present | `TABLE-NODES` | `V-1` | KEEP |
| A-16 | §3.2 L182–183 | This revision declares **no** conditional node | `TABLE-NODES`; §3.2 | `V-2` | KEEP |
| A-17 | §3.2 L184–187 | Exactly four items are dropped: `A17`, `A12`, `A16`, the pre-build `MANIFEST.sha256` | NONE (historical-comparison prose about the predecessor design) | none required — non-normative for this revision | **DELETE** (see §6.1) |
| A-18 | §3.3 L191–193 | **Every** count in the table below is a non-normative echo of a table in this document, checked by the self-consistency row `V-11` and by the mechanical pre-freeze battery | `TABLE-DECLARED-COUNTS` (§3.3 itself) | **V-11 checks only the failure-code count**; the other echoes are checked by `V-1`,`V-2`,`V-3`,`V-4`,`V-6`,`V-8`,`V-13`,`V-14`,`V-15` | **REWRITE** (false checker attribution — see §6.2) |
| A-19 | §3.3 L194–196 | **No** declared count may be treated as the authority for its own table | §3.3 itself; §15 | `DOCUMENT_BASIS`: §3.3 | KEEP |
| A-20 | §4.1 L232 | That table has nine rows | `TABLE-STAGES` | `V-2` | KEEP |
| A-21 | §4.1 L232–235 | `N8` creates no artifact and produces no evidence | `TABLE-STAGES` row `N8` | `V-2` | KEEP |
| A-22 | §4.2 L247–250 | `N2` creates three artifacts with an internal dependency but no sub-stage split | `TABLE-STAGES`; `TABLE-EDGES` rows 1–6 | `V-2`; `V-4` | KEEP |
| A-23 | §4.3 L262–263 | Rank assignment `0`…`9` over the ten groups | `TABLE-RANKS` (§4.3) | `V-3` | KEEP |
| A-24 | §4.3 L265–271 | The rank values are retained as verified; removing `S5`/`S6` leaves ten contiguous rank values `0`…`9` | `TABLE-RANKS` | `V-3` | KEEP |
| A-25 | §4.4 L276–277 | **No** dependency may be inferred from prose; no dependency exists that is not listed here; the surviving table is the complete graph | `TABLE-EDGES` | `V-4`/`V-5`; **no check enumerates edges from prose** | **REWRITE** (unverifiable closure clause — see §6.3) |
| A-26 | §4.4 L310–314 | The `S13` package-membership relations are **not** rows of the edge table | `TABLE-EDGES`; §9.6 | `V-4` (row set); `P21` | KEEP |
| A-27 | §4.5 L318–319 | Two equal-rank nodes are mutually independent by construction; every equal-rank pair must appear here with a basis | `TABLE-NONEDGES`; `TABLE-RANKS` | `V-6` | KEEP |
| A-28 | §4.5 L327–329 | `S0` is alone at rank 0, ranks 2–9 hold exactly one node each, so the non-edge set is complete at three rows | `TABLE-NONEDGES`; `TABLE-RANKS` | `V-6` | KEEP |
| A-29 | §4.6 L333–335 | Every dependency edge strictly decreases rank, so the graph is a DAG by construction | `TABLE-EDGES` | `V-4`/`V-5` | KEEP |
| A-30 | §5.1 L343 | Exactly four tier classes are used; no other tier label is admissible | §5.1 (vocabulary table) | `V-10` — but `V-21` is classed `MACHINE_AVAILABLE_NOW`, a fifth label outside §5.1's four | **REWRITE** (scope over-broad; see §5.3) |
| A-31 | §5.1 L347 | At this base `MACHINE_AVAILABLE_NOW` has **no members** among §5.2's predicates | `TABLE-PREDICATES` class column | `V-10` | KEEP |
| A-32 | §5.2 L390–395 | Every predicate in §5.2 is `MACHINE_REQUIRES_TIER1`, and none is described as enforced anywhere in this document | `TABLE-PREDICATES` class column | `V-10` | KEEP |
| A-33 | §5.2 L397–401 | `TARGET_SAFETY_NOT_VALIDATED` is removed; the existing derivation never compares an inventory | `TABLE-CODES` (absence); §14.4 | `V-7`; §14.4 measured facts | KEEP |
| A-34 | §6 L407 | Twelve invariants hold, each restating a rule given above | §6 enumeration `I-1`…`I-12` | `DOCUMENT_BASIS`: §6 lists 12; **no `V-*` counts invariants** | KEEP |
| A-35 | §6 L408–420 | `I-1`…`I-12` as individually stated (complete edge set, same-rank independence, closed anchor set, additive chain, no hybrid artifact, no branch selector, no future reference, verifier-derived truth, one measurement subject, byte/semantic discipline, minimization, no unbound normative field) | `TABLE-EDGES`; `TABLE-NONEDGES`; §9.1; §11; §12.1 | `V-4`/`V-5`/`V-6`/`V-16`/`V-18`/`V-12` | KEEP |
| A-36 | §7.1 L428–434 | Authority values come **only** from repository authority; `S3` may echo but never define; any mismatch fails closed | §7.2 tuple table; `TABLE-PREDICATES` `P1` | `P1`; `V-19` | KEEP |
| A-37 | §7.3 L455–460 | `S3` echoes exactly the listed set, and the producer authors only `argv`, declared root and token, `execution_mode` | §7.2; §7.3; §7.4 | `V-18`; `P1`/`P2` | KEEP |
| A-38 | §7.4 L464–468 | The **only** producer-authored values in `S3` are `argv`, the declared output root and token, `execution_mode`; no field admits `STANDING` | §7.3; §7.4 | `V-18` | KEEP |
| A-39 | §8.2 L495–500 | `identity.json` carries only pre-`B` values; `B`'s SHA, tree SHA and member blob ids are recorded forward only in `S10` | `TABLE-NODES` `S10` row; §8.6 | `P5b`; `V-16` | KEEP |
| A-40 | §8.3 L504–505 | The retained projection is measured against a fixture of 3 regular files, 4 directories, 0 symlinks | NONE (single measurement) | `DOCUMENT_BASIS`: recorded measurement | KEEP |
| A-41 | §8.3 L518 | Total including a **17-field** `identity.json` = 265,101 bytes | §8.2 L495–499 (which enumerates 10 named items); §8.3 row 8 | NONE — **no table owns the `identity.json` field set, and no `V-*` counts it** | **REWRITE** (unbound cardinality; see §5.5) |
| A-42 | §8.3 L520–526 | The `LC_CODE_SIGNATURE` region ends at EOF; the superblob does not; the remainder is zero padding | NONE (single measurement) | `DOCUMENT_BASIS`: recorded measurement | KEEP |
| A-43 | §8.3 L528–534 | Each index entry carries **only** `(type, offset)`; no literal length is carried | NONE (single measurement) | `DOCUMENT_BASIS`: recorded measurement | KEEP |
| A-44 | §8.4 L557–559 | The slice is 767 bytes plus newline = 768 bytes, and its sha256 is the B1 constant | §10.2 constant; `P7` | `P7`; `V-21` re-derivation row 20 | KEEP |
| A-45 | §8.4 L575–589 | The payload→`S8` transformation is optional; it is **NOT** required by `N8`, **NOT** required for B1 re-measurement, **NOT** a Generation-B gate, and no predicate/code/gate/check depends on it | `TABLE-PREDICATES`; `TABLE-CODES`; `TABLE-TIER1-GATE`; `TABLE-VERIFICATION-CHECKS` | `V-7`; gate row set §14.2; `V-10` | KEEP |
| A-46 | §8.5 L593–601 | The CodeDirectory digest is stable against CMS signing-time variation when all inputs are identical; byte-reproducibility of a signed bundle is unsatisfiable | NONE (measurement + argument) | `DOCUMENT_BASIS`: §8.5 argument | KEEP |
| A-47 | §8.6 L605–623 | `S9` has two identity layers, never conflated; no path inside `B` may contain `B`'s own SHA/tree SHA | `TABLE-NODES` `S9`/`S10` | `V-16` | KEEP |
| A-48 | §8.7 L632–634 | A retained digest of an elided object is evidence of the digest recorded at seal time, **not** of reconstructibility; the retained projection divides into exactly two classes | §8.7 class table | `P12`; `DOCUMENT_BASIS`: §8.7 table | KEEP |
| A-49 | §9.1 L651–654 | `S7` is one commit adding exactly `{S1,S2,S3,S4}`; the anchor set is a verifier constant; **no** manifest lives inside it | §9.1; `TABLE-EDGES` rows 2–6 | `P18a`; `V-4` | KEEP |
| A-50 | §9.1 L654–655 | `S7`'s SHA is recorded forward only; its lawful in-graph home is `S10` (rank 3 < 8) and the tracked run ledger | `TABLE-NODES`; `TABLE-EDGES` rows 23 | `V-4`; `P16` | KEEP |
| A-51 | §9.2 L663–665 | `N5` re-reads **all** anchored inputs and verifies byte match; **no** pre-build artifact is rewritten | `TABLE-EDGES` rows 3–6 | `P18b`; `V-16` | KEEP |
| A-52 | §9.3 L669–670 | **No** result artifact may name a later-ranked value (`I-7`) | `TABLE-EDGES`; `TABLE-RANKS` | **`P16` covers only `S11≺S12≺S10` and `S13` exclusion**; no check enumerates later-ranked naming generally | **REWRITE** (over-broad; see §6.3) |
| A-53 | §9.4 L676–677 | **Every** reference declares its class tag, and an untagged reference fails `P19` | `TABLE-REFERENCE-CLASSES`; `TABLE-PREDICATES` `P19` | `P19`; gate row 15 | KEEP |
| A-54 | §9.4 L686–692 | `P19` resolves every declared reference to exactly one of four arms; no reference may resolve to untracked/scratch/unresolvable | `TABLE-REFERENCE-CLASSES`; `P19` | `P19`; `V-17` | KEEP |
| A-55 | §9.5 L696–702 | **Every** digest recorded in this generation's own artifacts must resolve to a retained home by arm (a), (b) or (c) | `TABLE-REFERENCE-CLASSES`; `P20` | `P20`; gate row 16 | KEEP |
| A-56 | §9.6 L706–709 | `S13` is a pure-addition descendant; the three diffs are empty; every `S7`/`S9` path exists identically in `S13` | `P21`; §9.6 | `P21`; `V-16` | KEEP |
| A-57 | §9.6 L709–712 | Package membership is declared, not implied: exactly `S8`, `S11`, `S12`, `S10` are committed as new paths | §9.6; `TABLE-NODES` | `V-12`; `P16` | KEEP |
| A-58 | §9.7 L719 | The two closed constants are **not** inferred from the measured bundle | `TABLE-ENTITLEMENT-KEYS`; `P10` | `P10`; `V-18` | KEEP |
| A-59 | §9.7 L735–736 | The unchanged renderer emits exactly the three permitted keys and no other; the sealed payload's key set is exactly that set | `TABLE-ENTITLEMENT-KEYS` | `P10`; **`DOCUMENT_BASIS`: independently confirmed read-only in `scripts/stage-b-render-entitlements.py:20` (three returned keys, exactly the permitted set)** | KEEP |
| A-60 | §9.7 L744 | The permit set must never be defined from `S2`, `S8`, or the measured bundle | `TABLE-ENTITLEMENT-KEYS`; `P10` | `P10`; `V-18` | KEEP |
| A-61 | §10.2 L762–767 | B1 is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with the constant; no field supplies/overrides it; re-render equality is strictly weaker | `TABLE-PREDICATES` `P7`; §10.2 | `P7` | KEEP |
| A-62 | §10.2 L769–771 | Only `P5a`, `P6`, `P12` and `P19` together make `S8` and the seal trustworthy | `TABLE-PREDICATES` | `DOCUMENT_BASIS`: names four predicate rows | KEEP |
| A-63 | §10.3 L775–779 | The supported claim is `DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`; cryptographic owner attestation is never claimed | §2.3; §10.3 | `DOCUMENT_BASIS`: §2.3 restatement | KEEP |
| A-64 | §10.4 L784–791 | The record is consumed once; the first committed generation that records the id is the consuming generation | `TABLE-PREDICATES` `P17` | `P17`; gate row 13 | KEEP |
| A-65 | §10.4 L787–788 | `MEASURED` at this base: **zero** ids are consumed, so every future generation is the first | NONE (measurement over committed result manifests) | NONE — no `V-*` evaluates consumption state | KEEP (measurement, matching `N-12`/`P17`) |
| A-66 | §10.5 L795–800 | The seven listed sentences are false about this design and must never be written | §8.3; §8.7; §11.4→§12.4; `I-6` | `DOCUMENT_BASIS`: each sentence contradicted by a named section | KEEP |
| A-67 | §12.1 L822–825 | A field may enter tracked evidence **only if** it satisfies one of four admission conditions | §12.1; §12.4 table; §7.2 | `V-12` | KEEP |
| A-68 | §12.2 L829–837 | `S1` contains **only** the three named groups and nothing else, matching the renderer's consumed keys exactly | §12.2; renderer source | **`V-12` (field consumption) does not test closure against the renderer**; `DOCUMENT_BASIS`: `scripts/stage-b-render-entitlements.py:15–20` | **REWRITE** (falsified by `expanduser()`; see §5.4) |
| A-69 | §12.2 L840–841 | Because `S1` carries the effective write root, the renderer takes **no** unfrozen input, and `S2` depends on `S1` alone | §12.2; `TABLE-EDGES` row 1 | `V-4` | **REWRITE** (same defect as A-68; see §5.4) |
| A-70 | §12.3 L845–851 | **No** raw-discovery bytes/digest/fingerprint/personal field may appear in **any** tracked artifact, including the tracked run ledger | `TABLE-PREDICATES` `P25`; `TABLE-CODES` `RAW_DISCOVERY_RETAINED` | `P25`; gate row 18 | KEEP |
| A-71 | §12.4 L856–857 | A signing identity participates in exactly one governed check (`P11`) | `TABLE-PREDICATES` | `DOCUMENT_BASIS`: single `P11` row | KEEP |
| A-72 | §12.4 L864–869 | The seven forbidden field classes are **NOT RETAINED** in any artifact/generation | §12.4 retention table; `P13` | `P13`; gate row 11 | KEEP |
| A-73 | §12.4 L871–878 | The team identifier is structurally embedded in the retained `CodeDirectory` and cannot be erased; the projection does **not** "carry no team identifier" | §12.4; §8.3 row 5 | `DOCUMENT_BASIS`: measured; `P13` scope | KEEP |
| A-74 | §12.4 L880–892 | The eight narrower privacy claims (`P13`'s domain) | §12.4; `P13` | `P13` | KEEP |
| A-75 | §12.4 L908–922 | `GENERATION_SCOPED_ONLY` is proved structurally (schema/domain, predicate, branch inspection), never by literal `grep` | §7.2/§7.3/§7.4/§9.7/§12 field sets; §5.2; §6 `I-6` | `V-18` | KEEP |
| A-76 | §12.4 L920–922 | The revision-2 literal `grep` instrument (0 hits while its own commit contained 14) is deleted | NONE (historical-defect disclosure) | `DOCUMENT_BASIS`: §1.1 row 9 | KEEP |
| A-77 | §12.5 L926–930 | Raw discovery bytes, the Requirements blob, the CMS blob and chain, and the human-readable identity are not retained; the team identifier is not in that list | §8.7 class table; §12.4 | `P12`; `P13` | KEEP |
| A-78 | §12.6 L934–947 | The guarantee binds four surfaces and is a minimization guarantee, not byte erasure | §12.6; §12.4 | `DOCUMENT_BASIS`: §12.4/§12.6 congruence | KEEP |
| A-79 | §12.6 L949–954 | The guarantee's scope is exactly four surfaces; historical audit appearances are `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, not repaired by rewriting | §12.6 | `DOCUMENT_BASIS`: §12.6 | KEEP |
| A-80 | §12.6 L956–960 | New and modified tracked documents use `<repo-root>`/`<user-home>`; every new or modified file is scanned before commit | NONE (forward obligation) | NONE — forward-compliance obligation, disclosed as such | KEEP |
| A-81 | §13.1 L973–974 | The authority of the code vocabulary is this table; its §3.3 count is a derived echo checked by `V-11` | `TABLE-CODES` | `V-11` | KEEP |
| A-82 | §13.1 L1008–1013 | Every code whose condition existed only for the `OD-1(b)` branch is removed (eleven named) | NONE (historical-disposition prose) | `DOCUMENT_BASIS`: §2.2 | KEEP |
| A-83 | §13.1 L1021–1023 | Three codes are added in this revision | `TABLE-CODES` | `V-7`; `V-11` | KEEP |
| A-84 | §13.2 L1027–1030 | A code may be evaluated at multiple stages; the spec does **not** claim "every failure code appears at exactly one stage" and makes no completeness claim by literal-identifier search | `TABLE-CODES` | `V-9`; `V-11` | KEEP |
| A-85 | §14.2 L1043–1050 | **Generation B must not execute** until every row exists and verifies; every `MACHINE_REQUIRES_TIER1` predicate is named by ≥1 row; the unguarded check is `V-10` | `TABLE-TIER1-GATE`; `TABLE-PREDICATES` | `P22`; `P23`; `V-10`; `V-14` | KEEP |
| A-86 | §14.2 L1075–1078 | `P22`'s gate-coverage clause makes the table complete rather than illustrative; it is not a no-code Tier-0 generation | `TABLE-TIER1-GATE`; `TABLE-PREDICATES` | `P23`; gate row 19 | KEEP |
| A-87 | §14.3 L1082–1095 | The measured gap list (hard stub, no app argument, allowlist code absent, no admissible `C07` precedent, resource files unsealed) | NONE (measured at this base) | NONE — measurement; forward-recorded in the ledger | KEEP |
| A-88 | §14.4 L1099–1100 | `TARGET_SAFETY_NOT_VALIDATED` is removed; target safety is deferred to the governing contract | `TABLE-CODES` (absence); §14.4 | `V-7` | KEEP |
| A-89 | §14.4 L1115–1118 | `derive_target_safety_state` can never return `VALIDATED` in A′ | NONE (measured code behaviour) | NONE — measurement of preserved source | KEEP |
| A-90 | §14.4 L1123 | This spec asserts **no** target-safety result and creates no predicate, node or code for it | `TABLE-PREDICATES`; `TABLE-NODES`; `TABLE-CODES` | `V-7`; `V-8`; `V-11` | KEEP |
| A-91 | §14.4 L1128 | No orphan failure code remains in §13.1 | `TABLE-CODES` | `V-7` | KEEP |
| A-92 | §15 L1134–1137 | Each check states its class drawn **only** from the four §5.1 labels; there is no fifth label | §5.1; `TABLE-VERIFICATION-CHECKS` class column | `V-13` counts rows only — **`V-21` is classed `MACHINE_AVAILABLE_NOW`, outside §5.1's four** | **REWRITE** (same defect as A-30; see §5.3) |
| A-93 | §15 L1136–1137 | The §15 table is the authority for the check count; §3.3's value is a derived echo checked by `V-13` | `TABLE-VERIFICATION-CHECKS` | `V-13` | KEEP |
| A-94 | §15 L1163–1165 | `DOCUMENT_CHECK` verifies internal consistency only; `V-16` requires §14.2 capabilities and was not executed | `TABLE-VERIFICATION-CHECKS` | `DOCUMENT_BASIS`: §15 | KEEP |
| A-95 | §15 L1169–1171 | Every count-bearing row (`V-1`,`V-2`,`V-3`,`V-4`,`V-6`,`V-8`,`V-11`,`V-13`,`V-14`,`V-15`) counts the table it names and compares with §3.3's echo | `TABLE-VERIFICATION-CHECKS` | self-referential count row list — corroborated read-only: all ten named rows exist and each names a §3.3 echo | KEEP |
| A-96 | §16 L1177–1180 | The full 227-row matrix is referenced, not copied, and is not an input to any normative set-algebra instrument | NONE (external document cardinality) | `DOCUMENT_BASIS`: verified read-only (`TOTAL (rows in this matrix) = 227`) | KEEP |
| A-97 | §16.2 L1203–1205 | This specification defines **exactly two** closure domains, both explicitly enumerated, with a declared normalization key | `TABLE-CLOSURE-DOMAINS` (§16.2) | NONE — **no `V-*` counts closure domains** | KEEP (definitional; see §6.4) |
| A-98 | §16.2 L1209 | `PRIOR_MATERIAL_SET` is exactly the `P-MB-1`…`P-MB-18` groups, exactly **18** | external closeout document | `DOCUMENT_BASIS`: verified read-only, 18 distinct `P-MB-n` ids | KEEP |
| A-99 | §16.2 L1210 | `CURRENT_REMEDIATION_SET` is exactly `MB-1`…`MB-13`, exactly **13** | external closeout document | `DOCUMENT_BASIS`: verified read-only; `MB-1`…`MB-13` present, `MB-16`/`MB-18` correctly excluded | KEEP |
| A-100 | §16.2 L1212–1217 | Every member of both domains carries exactly one disposition row, and no disposition row names an identifier outside the domains | `TABLE-CLOSURE-DOMAINS` | NONE — ledger-side obligation, not a `V-*` row | KEEP |
| A-101 | §17 L1223–1226 | The target is 600–900 lines; the frozen candidate is longer; the exact count is recorded only in the ledger | NONE (self-declared budget) | `DOCUMENT_BASIS`: 1251 observed lines; deliberately not restated | KEEP |
| A-102 | §17 L1227–1230 | The load-bearing content is **six** machine-readable tables, named, with their row counts | `TABLE-LOAD-BEARING-TABLES` (§17); §3.3 | `V-15`; **counts independently verified read-only above** | KEEP |
| A-103 | §17 L1236–1238 | This revision removes two conditional nodes, five predicates, ten dependency edges, four declared non-edges and twelve failure codes | NONE (revision-delta prose) | NONE — no instrument; historical delta | KEEP |
| A-104 | §17 L1242–1243 | A future revision must not add a node, stage, rank, predicate, code, check or gate row without naming what it replaces | NONE (forward rule) | NONE — forward-governance rule | KEEP |

### Tally

| Metric | Value |
|---|---|
| **TOTAL** | **104** |
| **KEEP_COUNT** | **93** |
| **REWRITE_COUNT** | **10** (A-10, A-12, A-18, A-25, A-30, A-41, A-52, A-68, A-69, A-92) |
| **DELETE_COUNT** | **1** (A-17) |
| **UNBOUND_ASSERTIONS** | **2** — A-65 (`zero` ids consumed, §10.4 L787), A-89 (`derive_target_safety_state` can never return `VALIDATED`, §14.4 L1116) |

93 + 10 + 1 = 104. ✓

`UNBOUND_ASSERTIONS` are assertions with `AUTHORITATIVE_SOURCE = NONE` **and** no mechanical check:
**A-65** and **A-89**. Both are `MEASURED` statements about the preserved repository/base state rather than
claims about this revision's own closure surfaces, so neither is a normalization blocker; they are listed
because the contract requires the exact list. A-40/A-42/A-43/A-46 are also unbound measurements but are
explicitly scoped as fixture measurements, not closure claims.

### DELETE rows — exact text to delete

**A-17 (§3.2 L184–187).** Delete the entire sentence:

> Dropped from the historical design: `A17` (a redundant anchor digest home and
> the direct cause of the `A14↔A17` cycle; the anchor set is a verifier constant), `A12` (its surviving
> content is a subset of `S3`), `A16` (split by immutability timing only; no path has both a pre-build and a
> post-build half), and the pre-build `MANIFEST.sha256` (`S7`'s Git tree **is** the manifest).

*Why deletion is safe and why it is YAGNI:* every clause after the first restates a rule already owned
elsewhere — "the anchor set is a verifier constant" belongs to `TABLE-EDGES`/§9.1 (`P18a`), "`A12`'s
surviving content is a subset of `S3`" is a historical-comparison remark about a predecessor artifact that
this revision does not define, "split by immutability timing only" restates `I-5`/`I-7`, and "`S7`'s Git
tree is the manifest" restates §9.1's "no manifest lives inside that set". The deleted words carry no
admissible set-membership, no count consumed by §3.3, and no predicate or failure code. The preceding
sentence already documents the only live fact (`S5`/`S6` are undefined and preserved by reference). The
§3.2 heading's word "counts" does **not** depend on this sentence: the live counts are `V-1` (nodes) and
`V-2` (conditional nodes = 0), both sourced from `TABLE-NODES`.

### REWRITE rows — exact replacement text

**A-10 (§2.2 L129–132).** Replace the trailing clause only:

- old: `widening — all of which this revision preserves (§11.3). No written conflict is therefore recorded.`
- new: `widening — all of which this revision preserves (§9.7, §12.4). No written conflict is therefore recorded.`

**A-12 (§3.1 L155–156).** Replace:

- old: `Every node has exactly one creating stage, exactly one owner and at least one named consumer.`
- new: `Every node has exactly one creating stage and exactly one owner. Every node except the terminal retention surface `S13` names at least one artifact consumer; `S13`'s consumers are the tracked run ledger and later audits, by path.`

*(This makes the prose match what `V-12` can and does check — a non-empty consumer cell — instead of an
unqualified "named consumer" whose instance for `S13` is not a named artifact; see §5.1.)*

**A-18 (§3.3 L193–194).** Replace:

- old: `and each declared value is independently re-derived and checked by the self-consistency row `V-11` and by the mechanical pre-freeze battery.`
- new: `and each declared value is independently re-derived and checked by the count-bearing rows of §15 (`V-1`, `V-2`, `V-3`, `V-4`, `V-6`, `V-8`, `V-11`, `V-13`, `V-14`, `V-15`) as listed per row in the "Checked by" column.`

**A-25 (§4.4 L276).** Replace:

- old: `No dependency may be inferred from prose; no dependency exists that is not listed here.`
- new: `No dependency may be inferred from prose: this table is the sole graph of record, and the count 28 is a derived echo of TABLE-EDGES, never its authority.`

**A-30 (§5.1 L343).** Replace:

- old: `Exactly four classes are used; no other tier label is admissible.`
- new: `Exactly four classes are used for the §5.2 predicate rows; no other tier label is admissible there. The `MACHINE_AVAILABLE_NOW` label is additionally used by the one §15 verification row whose subject already exists at this base, and by no predicate row.`

**A-41 (§8.3 L518).** Replace:

- old: `| | **Total including a 17-field `identity.json`** | **265,101** | `MEASURED` for a 759-byte manifest; zlib level 6 of the members is 70,154 B |`
- new: `| | **Total including `identity.json` as enumerated in §8.2** | **265,101** | `MEASURED` for a 759-byte manifest; the field list is the §8.2 enumeration and no field count is asserted here; zlib level 6 of the members is 70,154 B |`

**A-52 (§9.3 L669–670).** Replace:

- old: `No result artifact may name a later-ranked value (`I-7`).`
- new: `No result artifact may name a later-ranked value; `P16` enforces the governed instances (`S11 ≺ S12 ≺ S10`, and `S10` excluding itself and `S13`'s commit SHA) and the rank discipline of TABLE-EDGES is checked by `V-4`/`V-5`.`

**A-68 (§12.2 L836–837).** Replace:

- old: `**That is the complete set — three groups and nothing else**, matching `scripts/stage-b-render-entitlements.py`'s consumed keys exactly.`
- new: `**That is the complete set — three groups and nothing else** of the discovery-document keys the renderer consumes, matching `scripts/stage-b-render-entitlements.py`'s consumed keys exactly. A fourth environmental input exists and is declared here rather than elided: the renderer resolves every path through `pathlib.Path.expanduser()`, so the effective value of `HOME` participates in the render. `HOME` is a read-only ambient input, not a field of the discovery document, and `S1` carries no field for it.`

**A-69 (§12.2 L839–841).** Replace:

- old: `Because `S1` carries the effective write root, the renderer takes **no** unfrozen input, and `S2` depends on `S1` alone (§4.4 row 1) — which is why `S2` has no dependency on `S3`.`
- new: `Because `S1` carries the effective write root, the renderer's *document* input is fully frozen, and `S2` depends on `S1` alone (§4.4 row 1) — which is why `S2` has no dependency on `S3`. The ambient `HOME` resolution above is environment state, not a document input, and is not a dependency of `S2` on any artifact.`

**A-92 (§15 L1134–1136).** Replace:

- old: `Each check states its class, drawn **only** from the four §5.1 labels.`
- new: `Each check states its class, drawn **only** from the four §5.1 labels, with the single declared exception of `V-21`, whose subject already exists at this base and whose class is therefore `MACHINE_AVAILABLE_NOW`; no predicate row uses that label.`

---

## 2. Task 2 — Duplicated derived facts

Scope: every place a numeric/cardinality value derivable from a normative table is stated, and whether a
**named mechanical check re-derives it from that table**. Literal `1251` does **not** occur in the document
text (the only line-count statements are §17 L1223–1226, which deliberately refuse to assert a count), so
it contributes one row below rather than a hit list. `1099` occurs once, historically, as a revision-2
identity, and `227` occurs three times, referencing an external matrix.

| # | Literal / derived value | Where stated | Derivable from | Named check re-derives it? | Classification | Recommendation |
|---|---|---|---|---|---|---|
| D-1 | Nodes **12** | §3.3 L200 | `TABLE-NODES`, §3.1 rows | **YES** — `V-1` | checked echo | KEEP |
| D-2 | Conditional nodes **0** | §3.3 L201 | `TABLE-NODES`; §3.2 | **YES** — `V-2` | checked echo | KEEP |
| D-3 | Nodes **twelve** (prose) | §3.2 L182 (`All twelve nodes of §3.1`) | `TABLE-NODES` | **YES** — `V-1` re-counts the table; the prose literal is redundant with §3.3's echo | checked but duplicated prose echo | **REWRITE-to-derivation** (see §6.5) |
| D-4 | Stages **9** (`N0`…`N8`) | §3.3 L202; §4.1 L232 (`That table has nine rows`) | `TABLE-STAGES`, §4.1 rows | **YES** — `V-2` | checked echo (twice) | KEEP; §4.1's sentence is a duplicate echo → preferred REWRITE-to-derivation |
| D-5 | Sub-stages **5** | §3.3 L203 | `TABLE-SUBSTAGES`, §4.2 rows | **YES** — `V-2` | checked echo | KEEP |
| D-6 | Rank groups **10** | §3.3 L204; §4.3 L263 (`Ten rank groups.`) | `TABLE-RANKS`, §4.3 | **YES** — `V-3` | checked echo (twice) | KEEP primary; duplicate prose echo → REWRITE-to-derivation |
| D-7 | Dependency edges **28** | §3.3 L205; §17 L1228 (`the 28-row dependency edge table`) | `TABLE-EDGES`, §4.4 rows | **YES** — `V-4` (and §3.3 row cites `V-5`, which also scans the table) | checked echo (twice) | KEEP primary; §17 duplicate → REWRITE-to-derivation |
| D-8 | Declared non-edges **3** | §3.3 L206; §4.5 L328 (`complete at three rows`); §17 L1228 (`the 3-row declared non-edge table`) | `TABLE-NONEDGES`, §4.5 rows | **YES** — `V-6` | checked echo (three times) | KEEP primary; the other two → REWRITE-to-derivation |
| D-9 | Predicates **29** (`P1`…`P25` + sub-ids) | §3.3 L207; §17 L1229 (`the 29 predicates`) | `TABLE-PREDICATES`, §5.2 rows | **YES** — `V-8` | checked echo (twice) | KEEP primary; §17 duplicate → REWRITE-to-derivation |
| D-10 | Failure codes **29** | §3.3 L208; §13.1 heading L971 (`Vocabulary — 29 codes`); §17 L1229 (`the 29 failure codes`) | `TABLE-CODES`, §13.1 rows | **YES** — `V-11` | checked echo (three times) | KEEP primary; the heading literal and §17 duplicate → REWRITE-to-derivation |
| D-11 | Indexed invariants **12** (`I-1`…`I-12`) | §3.3 L209; §6 L407 (`Twelve invariants hold`) | §6 enumeration; `TABLE-INVARIANTS` does not exist | **NO** — `V-12` (the cited checker) does not count invariants; no `V-*` does | **unchecked copy with a false checker citation** | **REWRITE** — re-cite or derive (see §6.6) |
| D-12 | Verification checks **21** (`V-1`…`V-21`) | §3.3 L210; §15 L1134 (`V-1`…`V-21`); §17 L1230 (`21 verification checks`) | `TABLE-VERIFICATION-CHECKS`, §15 rows | **YES** — `V-13` | checked echo (three times) | KEEP primary; §15/§17 restatements → REWRITE-to-derivation |
| D-13 | Tier-1 gate rows **20** | §3.3 L211; §17 L1229 (`the 20-row N8 gate`) | `TABLE-TIER1-GATE`, §14.2 rows | **YES** — `V-14` | checked echo (twice) | KEEP primary; §17 duplicate → REWRITE-to-derivation |
| D-14 | Load-bearing machine-readable tables **6** | §3.3 L212; §17 L1227 (`the load-bearing content is six machine-readable tables`) | §17 enumeration; `TABLE-LOAD-BEARING-TABLES` is not a distinct table | **YES** — `V-15` counts "the load-bearing machine-readable tables named in §17" | checked echo (twice); instrument exists | KEEP primary; §17 enumeration is the authority, the literal is the echo — reverse-direction echo is a normalization hazard → REWRITE-to-derivation |
| D-15 | Three named groups of `S1` inputs | §12.2 L836 (`three groups and nothing else`) | `TABLE-S1-FIELDS` does not exist (prose enumeration only) | **NO** | unchecked copy of an uncounted set | **REWRITE-to-derivation** (§5.4) |
| D-16 | Eight named read roots | §12.2 L829–832 | prose enumeration only | **NO** | unchecked copy | KEEP (enumeration *is* the authority; no separate echo exists) |
| D-17 | Three permitted / four prohibited entitlement keys | §9.7 L722–733, L735–736, §14.2 row 9 ("each of the four prohibited network keys") | `TABLE-ENTITLEMENT-KEYS` (the code block) | **NO** `V-*` counts the sets; `P10` enforces membership against them, gate row 9 exercises "each of the four" | literal is set membership, not a derived cardinality | KEEP (see §4) |
| D-18 | Six key items of `identity.json` | §8.2 L495–499 prose; §8.3 L518 asserts **17 fields** | **no table enumerates the field set** | **NO** | stale/unbound copy | **REWRITE** (A-41, §5.5) |
| D-19 | `S13` package members **four** | §9.6 L710 (`S8`, `S11`, `S12`, `S10`) | `TABLE-NODES`; §9.6 | **NO** `V-*` counts them; `P21`/`P16` exercise the relation | enumeration, not a numeric echo | KEEP |
| D-20 | 227-row matrix | §1 table L35; §16 L1177; §16.2 L1204; §17 L1234 | external `LANE-F-findings-matrix.md` | **NO** in-document check; verified read-only here (matrix states `227 rows` and two reconciliations sum to 227) | external cardinality | KEEP |
| D-21 | `P-MB` **18** / `MB` **13** | §16.2 L1209–1210 | external closeout documents | **NO** in-document check; verified read-only here (18 distinct `P-MB-n`; `MB-1`…`MB-13`) | external cardinality | KEEP |
| D-22 | `1099` (revision-2 line identity) | §1.1 L5 | historical record | N/A | historical identity, not a derived fact | KEEP |
| D-23 | `1251` | **not present in the document** | — | — | — | no action (see note) |
| D-24 | Target 600–900 lines | §17 L1223 | NONE (budget, not derived) | **NO** — and §17 deliberately refuses to assert the actual count | correct YAGNI behaviour | KEEP — this is the model the rest of the document should follow |

**Note on D-23 (`1251`).** The lane brief asks whether the literal `1251` is load-bearing, a checked echo,
or a stale copy. Observation: `grep -nE '(^|[^0-9])1251([^0-9]|$)' <spec>` returns nothing; the document
never states its own length. §17 L1225–1227 explicitly says the exact line count "is recorded there [the
ledger] and in the turn's final report, not asserted here as a fixed number that a later edit could
falsify." That is precisely the requested normalization rule applied correctly, and it should be the
pattern used to resolve D-3, D-4 (second copy), D-6, D-7, D-8, D-10, D-12, D-13, D-14 and D-15.

**Priority ordering for remediation.** D-11 (false checker citation) is the only derived-fact row where the
document cites an instrument that does not perform the check. D-15/D-18 are unbound copies. Everything else
is a checked echo, and the only residual work is deleting the redundant second and third restatements —
pure deletion, no new prose.

---

## 3. Task 3 — Stable table identities

**Proposal: seven identifiers, one per load-bearing machine-readable table, plus two that the document
already treats as normative surfaces but that currently have no identifier.** No identifier is proposed for
a non-load-bearing table. "Load-bearing" is taken from §17 L1227–1230, which is the document's own
enumeration of six, plus §16.2's closure-domain table, whose members are a normative set. I recommend
**not** inventing identifiers for the remaining 18 markdown tables (25 total − 7 load-bearing), because none
is consumed by a predicate, a check, or a row count.

| Identifier | Table it names | Current section | Why load-bearing | Existing normative cross-references that should cite the identifier instead of a section number |
|---|---|---|---|---|
| `TABLE-NODES` | Node/artifact table (12 rows) | §3.1, L158–171 | Row set behind the declared node count; `V-1`/`V-2`/`V-12` count and validate it; `I-12`/`V-12` bind consumers to it | §3.2 L182 ("All twelve nodes of §3.1"); §3.3 L200 ("count of §3.1 rows"); `V-1` ("the `S`-rows of §3.1"); `V-12` ("every §3.1 node names ≥1 consumer"); §9.6 L710–711 |
| `TABLE-STAGES` | Stage table (`N0`…`N8`) | §4.1, L220–230 | Row set behind the declared stage count; `V-2` | §3.3 L202; §4.1 L232 ("That table has nine rows"); §6 `I-5` |
| `TABLE-SUBSTAGES` | Sub-stage table (5 rows) | §4.2, L239–245 | Row set behind the declared sub-stage count; `V-2` | §3.3 L203; `V-2` |
| `TABLE-RANKS` | Rank-assignment statement (10 groups) | §4.3, L262–263 | Rank set referenced by the edge and non-edge tables; `V-3` | §3.3 L204 ("distinct ranks in §4.3"); `V-3` ("distinct ranks in §4.3"); `V-4` ("the rank set of §4.3"); `V-6` ("sharing a rank in §4.3") |
| `TABLE-EDGES` | Dependency edge table (28 rows), currently `I-1` | §4.4, L279–308 | **The** normative graph; `V-4`/`V-5`/`I-1` | §3.3 L205 ("count of §4.4 rows"); §4.4 L277; §4.5 L327; §6 `I-1` L408 ("§4.4 is the complete edge set"); §9.3 L670 ("`I-7`"); §16 `RC-A` L1184; `V-4`, `V-5`, `V-10`; §15 L1168 ("the explicit edge table of §4.4") |
| `TABLE-NONEDGES` | Declared non-edge table (3 rows), currently `I-2` | §4.5, L321–325 | Normative closure of same-rank pairs; `V-6`/`I-2` | §3.3 L206 ("count of §4.5 rows"); §4.5 L329; §6 `I-2` L409; `V-6` |
| `TABLE-PREDICATES` | Predicate table (29 rows) | §5.2, L359–388 | Normative predicate set; `V-7`/`V-8`/`V-10`/`P23` | §3.3 L207 ("count of §5.2 rows"); §5.1 L347 and L353–354; §13.1 `GATE_COVERAGE_INCOMPLETE` L1005; §14.2 L1049; `V-7`, `V-8`, `V-10` |
| `TABLE-CODES` | Failure-code vocabulary (29 rows) | §13.1, L976–1006 | Normative code set; `V-7`/`V-9`/`V-11` | §3.3 L208 ("count of §13.1 rows"); §13.1 heading L971; `V-7`, `V-9`, `V-11`; §14.4 L1128 |
| `TABLE-TIER1-GATE` | `N8` Tier-1 gate rows (20 rows) | §14.2, L1053–1073 | Gate authority; `P22`/`P23`/`V-14` | §3.3 L211 ("count of §14.2 rows"); §14.2 L1047–1048 ("This table is the authority for the gate's row count"); §13.1 `GENERATION_B_TIER1_GATE_UNMET` L1004; `V-14` |
| `TABLE-VERIFICATION-CHECKS` | Verification checks (21 rows) | §15, L1140–1161 | Check authority; `V-13`; `V-15` counts named tables | §3.3 L210 ("count of §15 rows"); §15 L1136–1137 ("This table is the authority for the check count"); `V-13`; `V-20`'s self-exclusion clause |
| `TABLE-CLOSURE-DOMAINS` | Deterministic closure domains (2 rows) | §16.2, L1208–1210 | Normative membership sets consumed by the ledger disposition duty and by `MC-4`/`MB-11` | §3.3 (none — no count row); §16 `RC-D` L1187 ("§16.2"); §16.1 `MC-4` L1197; §16.2 L1203–1205 |

**Minimality argument.** `TABLE-NODES`, `TABLE-STAGES`, `TABLE-SUBSTAGES`, `TABLE-RANKS`, `TABLE-EDGES`,
`TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE` and `TABLE-VERIFICATION-CHECKS`
are the ten surfaces that §3.3 and §15 jointly treat as derivable authorities — the exact ten rows listed
in §15 L1169–1171. `TABLE-CLOSURE-DOMAINS` is added because §16.2 defines normative membership and its
instrument is currently anchored to a mutable section number. Seven identifiers would suffice for a
strictly §17-bounded reading; I propose eleven because the two *additional* rank/sub-stage surfaces carry
declared counts that §3.3 sources to a section number. **No identifier is proposed for** the §1 authority
table, §1.1 change table, §2.2 decision table, §3.3 echo table itself, §4.3 relation-symbol table, §5.1
vocabulary table, §7.2 tuple table, §8.3/§8.7 measurement tables, §9.4 reference-class table, §11 byte-
discipline table, §12.4 retention table, §16 class table, §16.1 finding table — none is a set whose
cardinality or membership is consumed by a predicate, a failure code, a gate row, or a check.

**Two identifiers the document already uses and should retain as aliases, not replace.**
`I-1` and `I-2` are currently used as table names in the §4.4/§4.5 headings, but §6 defines `I-1`/`I-2` as
*invariants*, not tables. That is a name collision: §3.3 and `V-4`/`V-6` cite the *tables* while §6 cites
the *invariants* under the same tokens. Adopting `TABLE-EDGES`/`TABLE-NONEDGES` resolves the collision and
is a deletion of ambiguity, not an addition of prose.

---

## 4. Task 4 — Non-blocking cleanup triage

### 4.1 `S13` consumer wording — **non-blocking, local, deterministic**

- **Location:** §3.1 L171 (consumer cell), governed by the completeness claim at §3.1 L155.
- **Evidence:** the `S13` row's consumer cell reads `the tracked run ledger and later audits (by path)` —
  the only cell in the twelve-row `TABLE-NODES` that names no artifact. Every other row names artifacts.
- **Assessment:** `S13` genuinely **is** consumed — §1.1 row 15 states the second-order defect was exactly
  "`S13` had no named consumer" and marks it closed. §3.1 L171 and §13.1 L1004 (the ledger carries the
  pre-entry gate record) show the tracked run ledger does consume `S13`'s commit SHA by path. So the
  underlying model is closed; what survives is an over-broad sentence: "at least one **named** consumer"
  for a cell whose consumer is a document class rather than a named artifact.
- **Minimal fix:** the A-12 rewrite in §1 above (split the sentence, state `S13`'s consumers explicitly). Do
  not add prose to the table cell; do not add a check row.

### 4.2 Table-count prose — **non-blocking; one stale cross-reference**

- **Location:** §1.1 row 15 L55 (`§16 miscounted its own tables | **Closed** (§5, §10.4, §15, §16)`).
- **Evidence:** I enumerated every markdown table: **25** (`grep -c` over header-separator rows). §16
  currently contains two tables (the `RC-A`…`RC-E` class table at L1183 and the `MC-1`…`MC-5`/`N-12`
  accounting table at L1193) and makes **no** count claim in the current text. The table-count claim that
  exists is §3.3 L212 ("Load-bearing machine-readable tables | **6** | §17 | `V-15`") and §17 L1227–1230
  ("the load-bearing content is **six** machine-readable tables"), and those two are **mutually consistent**
  and verified: `V-15` counts the tables named in §17, and §17 names exactly six.
- **Assessment:** the *underlying defect* is closed (no surviving miscount). The §1.1 row 15 pointer to §16
  is a stale target: §16 does not hold the table-count claim, §3.3/§17/`V-15` do. This is a
  **cross-reference** defect, not a count defect, and it is non-blocking.
- **Minimal fix:** in §1.1 row 15, replace `§16` in the disposition cell with `§3.3, §17` (or delete the
  parenthetical target list; the disposition is already "Closed"). Pure deletion is acceptable here.
- **Not a defect:** §17's "six" versus the document's 25 tables is correct scope, not disagreement: §17 says
  *load-bearing machine-readable* tables; §3.3's row and `V-15` use the identical qualifier.

### 4.3 Placeholder-check wording (§15 `V-20`) — **non-blocking, local, deterministic**

- **Location:** §15 `V-20` row, L1160.
- **Evidence:** the method cell specifies a deterministic scanner, a data-not-narrative pattern list, one
  pattern per command-line argument, and a heading-with-no-body pattern; then carves out "this row's own
  method cell excluded from its domain"; the expected cell is `zero hits outside this row's own method cell`.
- **Assessment:** the *shape* is acceptable post-`MB-11` — the check no longer needs a literal grep and the
  self-match is disclosed and scoped rather than hidden. Two wording gaps remain, both cosmetic:
  (i) the domain object is unnamed — "this document" should name the file, since `V-20` is a
  `DOCUMENT_CHECK` that must be executable against `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`;
  (ii) the domain exclusion is one cell wide, which is deterministic but only if the scanner's exclusion is
  expressed as a cell-coordinate range (row identity plus column) rather than as free text.
- **Minimal fix (optional):** name the file in the method cell and state the exclusion as
  "the single method cell of row `V-20` of `TABLE-VERIFICATION-CHECKS`". No new row, no new check.

### 4.4 Renderer / signing-identity wording — **non-blocking; one falsified completeness claim**

- **Location:** §12.2 L829–841 (renderer input closure); §9.7 L735–736 (renderer output); §12.4 L862–869
  (signing identity retention).
- **Evidence (read-only, in this worktree):**
  - `scripts/stage-b-render-entitlements.py:15–20` reads exactly the eight `roots` keys named in §12.2,
    plus `tool_dependency_roots` and `python_dependency_roots`, and returns exactly the three permitted
    entitlement keys. **§12.2's field enumeration and §9.7's "exactly the three permitted keys and no
    other" are corroborated.**
  - The same function resolves **every** path through `exact()`, which calls
    `pathlib.Path(path).expanduser().resolve()`. `expanduser()` consumes `HOME`. `HOME` is therefore an
    input to the render, and it is not among the three groups §12.2 declares as "the complete set".
  - §12.4's retention table (L861–869) is consistent with §8.3 row 5 and `P13`'s declared scan domain: the
    bundle identifier is retained in `S4` and consumed by `P11`; the CodeDirectory identity, the −2 slot
    digest and the CMS digest live in the seal's `identity.json` and are consumed by `P5a`/`P11`/`P12`; the
    seven forbidden classes are excluded. I found **no** residual contradiction there — the team-identifier
    disclosure (`MB-1`) is stated as minimization and is consistent with §12.5/§12.6.
- **Assessment:** the renderer wording defect is real but narrow. "`S1` contains only the
  renderer-effective values … That is the complete set — three groups and nothing else … the renderer takes
  **no** unfrozen input" is **falsified** by `expanduser()`. The renderer does take one ambient unfrozen
  input, whose influence is bounded (a `~`-prefixed path string is expanded before equality is checked) but
  not zero. Under the normalization rule this is exactly the class of prose the lane exists to catch:
  prose re-stating a closure that no instrument derives.
- **Minimal fix:** the A-68/A-69 rewrites in §1 (declare `HOME` as an ambient read-only input in prose;
  narrow "no unfrozen input" to the document input). Do **not** add a predicate, a code, a field, or a
  check. Blocking status: **non-blocking** for a specification that authorizes no implementation, but it
  should be fixed in the same pass because it is local, deterministic, and currently a false completeness
  claim.

### 4.5 Stale measurement-home prose — **non-blocking; one unbound cardinality**

- **Location:** §8.3 L516 and L518 (`identity.json` member row and the 17-field total), against §8.2
  L495–499.
- **Evidence:** §8.2 enumerates the manifest's content in one sentence: CodeDirectory identity class,
  `codeLimit`, page size, slot digests, elided-blob digests, bundle identifier, verifier-derived authority
  tuple, `B`'s parent commit SHA, projection path list. That is **ten** named items; a reasonable partition
  (e.g. the authority tuple counted per term, the two digest groups counted per member) can reach seventeen,
  but **no table enumerates the field set and no `V-*` counts it**. §8.3 row 8 sources the field set to
  "the declared field set of §8.2", and §8.2 never declares a field *count*.
- **Assessment:** this is a stale measurement-home in the precise sense the lane targets: a value
  (17 fields, and by extension the 265,101-byte total) whose stated home (§8.2) does not hold it and which
  no instrument re-derives. It is not a contradiction — the two texts can be reconciled — but the literal
  carries no authority and cannot be checked.
- **Minimal fix:** the A-41 rewrite in §1 (drop the literal, point at the §8.2 enumeration). Alternative, if
  the 17-field shape is load-bearing for the byte total: add the field enumeration to `TABLE-NODES`'s §8.2
  sentence as an explicit list — but that is *adding prose*, and the byte total does not gate anything
  (`P12` gates elision-digest validity, not manifest size). **Prefer the deletion.** Blocking: no.

### 4.6 Bad section references — **non-blocking; one live stale reference**

I enumerated every `§N`/`§N.M` token in the document (86 token instances, 52 distinct targets) and resolved
each against the actual heading set. **This document's own sections** are `1`, `1.1`, `1.2`, `2`, `2.1`,
`2.2`, `2.3`, `3`, `3.1`, `3.2`, `3.3`, `4`, `4.1`–`4.6`, `5`, `5.1`, `5.2`, `6`, `7`, `7.1`–`7.4`, `8`,
`8.1`–`8.7`, `9`, `9.1`–`9.7`, `10`, `10.1`–`10.5`, `11`, `12`, `12.1`–`12.6`, `13`, `13.1`, `13.2`, `14`,
`14.1`–`14.4`, `15`, `16`, `16.1`, `16.2`, `17`.

**Live stale — this document's own:**

| Ref | Location | Target exists? | Resolution |
|---|---|---|---|
| `§11.3` | §2.2 L132 ("all of which this revision preserves (§11.3)") | **NO** — §11 has no subsections | **Stale.** The preserved C²-mirroring clauses live in §9.7 (entitlement policy, no network widening) and §12.4 (designated-requirement form, signing identity). Fix = A-10 rewrite. **This is the one live stale reference in the document.** |

**Historical quotations — this document's own revision-2 numbering, not this revision's:**

| Ref | Location | Assessment |
|---|---|---|
| `§7.6` (×2), `§11.4` (×2) | §1.1 row 3 L43 | These describe **revision 2's** section numbers and are quoted defect text inside a removal paragraph; they are excluded from the assertion inventory by the stated rule (quoted historical defect text). They are self-consistent as history (rev-2 §11 was this revision's §12) but as *reader-facing navigation* they now point nowhere. Non-blocking. **Minimal fix (preferred: deletion)** — drop the two trailing citations `, contradicting §11.4` and `(§11.4)` from the row, since the row's normative content is the disposition, not the old coordinates. |
| `§14` in §1.1 row 4 L44 (`§14 V-8/V-9`) | historical rev-2 coordinates | Same class; the row's live content is `MB-2`'s disposition. Non-blocking. |
| `§9.1`, `§9.2`, `§4.2` in §1.1 rows 2/5/9 | historical defect text | Same class; §9.1's "authority path" phrasing is confusing (§9.1 is the pre-build anchor, not an authority path) but the row is a disposition, not a rule. Non-blocking. |
| `§15` in §1.1 row 13 L53 (`the closure domains with a declared normalization key (§15)`) | **Wrong target under the current numbering** — the closure domains are in **§16.2**, and §1.1 row 15 lists §15 as the `V-25` fix. | Non-blocking pointer defect. Minimal fix: change `(§15)` to `(§16.2)` in row 13. |
| `§14`, `§15`, `§16` in §1.1 row 15 L55 | disposition targets | §15 is correct for the `V-25` fix; `§16` is stale for the table-count claim (see §4.2). Non-blocking. |
| `V-24`, `V-25` at L53/L55 | tokens do not exist as checks in this revision | Historical instrument names inside quoted defect text; §15 correctly defines only `V-1`…`V-21`. Non-blocking, and **not** a missing-check defect. |

**Correctly external (not this document's sections) — no action:**

| Ref | Location | Belongs to |
|---|---|---|
| `§5` (×2) | L68, L752 | `CANONICAL_CONTRACTS.md` |
| `§11.5` (×2) | L400, L1120 | C² rev-6 |
| `§7.1` | L737 | C² rev-6 |
| `§15.3` | L739 | C² |
| `§28` (×2) | L740, L901 | C² rev-6 |
| `§6.3` | L125 | the design-ruling record of §2.2 (labelled "design record §6.3") |

**Verified-correct internal references of note:** `§4.4` in `I-1`/§3.3/`V-4`; `§4.5` in `I-2`/§3.3/`V-6`;
`§5.2` in `P23`/`V-7`/`V-8`/`V-10`; `§13.1` in `V-7`/`V-9`/`V-11`; `§14.2` in `P22`/`V-10`/`V-14`; `§15` in
`V-13`; `§17` in `V-15`; `§3.3` in `V-1`/`V-2`/`V-3`/`V-4`/`V-6`/`V-8`/`V-11`/`V-13`/`V-14`/`V-15` — all
resolve to the intended headings. `§3.3` and `§17`'s "six load-bearing machine-readable tables" agree with
each other and with `V-15`.

---

## 5. Cross-reference defects found while building the inventory

These are the substantive findings of the lane, stated once in one place.

1. **`§11.3` does not exist** (§2.2 L132) — the only live dead internal reference (see §4.6).
2. **§3.3's checker attribution is false for twelve of thirteen rows** (§3.3 L193–194) — the blanket claim
   cites `V-11`, which re-derives only the failure-code count. The per-row "Checked by" column is correct;
   the blanket sentence is not. This is the single most normalization-relevant defect in the document: it is
   a prose restatement of a mapping that the table itself already owns correctly.
3. **`V-12` is cited as the invariant-count check** (§3.3 L209) and does not count invariants; no `V-*`
   does. Eleven of thirteen §3.3 rows cite a check that exists in §15; this one does not.
4. **`identity.json` is asserted to have 17 fields** (§8.3 L518) with no field-set table and no counting
   check (see §4.5).
5. **§12.2's renderer-input closure is falsified by `expanduser()`** (see §4.4).
6. **§4.4's and §9.3's completeness clauses are broader than any instrument** (§4.4 L277 "no dependency
   exists that is not listed here"; §9.3 L669–670 "no result artifact may name a later-ranked value").
   `V-4`/`V-5` validate the listed rows and the listed rank discipline; neither enumerates candidacy from
   prose, and `P16` governs only the `S11 ≺ S12 ≺ S10` chain. These are the *same* class of over-claim that
   §13.2 explicitly refuses for failure codes — the document rejects the over-claim in one place and
   retains it in two others.
7. **`I-1`/`I-2` name both an invariant and a table** (§6 L408–409 vs the §4.4/§4.5 headings) — a token
   collision that `TABLE-EDGES`/`TABLE-NONEDGES` would delete.
8. **§4.5 L329 cites `V-6`; §4.3 L271 cites `V-3`/`V-4`/`V-5` for the same surfaces.** Both attributions
   are defensible (`V-4` and `V-5` overlap on the edge table), but the document gives two different
   instruments for one cardinality depending on which paragraph you read. No behavioural consequence;
   flagged for the normalization pass only.

## 6. Task 1 detail — rationale for every non-KEEP row

- **6.1 A-17 (DELETE).** Justified in §1 above.
- **6.2 A-18 (REWRITE).** Justified in §5.2. The replacement is a pointer to the per-row column that is
  already correct, so the rewrite *deletes* a false blanket claim and adds no new fact.
- **6.3 A-25, A-52 (REWRITE).** Justified in §5.6. Both rewrites replace an unverifiable closure clause
  with the instrument that exists.
- **6.4 A-30, A-92 (REWRITE).** §5.1's four-label vocabulary governs the `TABLE-PREDICATES` class column and
  `V-10` checks exactly that. `V-21` is classed `MACHINE_AVAILABLE_NOW`, which is **not** one of the four
  labels, and §5.1 itself already scopes the emptiness claim to "§5.2's predicate rows only" (L353). So the
  document knows the distinction in one place and contradicts it in two others. The rewrite adopts the
  existing, correct scope. No new label, no new row.
- **6.5 D-3/D-4/D-6/D-7/D-8/D-10/D-12/D-13/D-14 (REWRITE-to-derivation, prose copies only).** These are
  duplicate echoes of already-checked values. Deleting the duplicate and pointing at §3.3 + the named
  `V-*` row loses nothing: the number remains stated exactly once, in §3.3, with its checker named. I
  recommend this because the lane rule prefers derivation over restatement, **but I explicitly do not
  claim these are defects** — each is checked. They are YAGNI deletions, and the primary echo in §3.3 must
  stay.
- **6.6 D-11 (REWRITE, the one derived-fact defect).** §3.3's invariant row must either cite a check that
  counts §6's enumeration or cite no check. Prefer deriving: `I-12` is checked by `V-12`; the twelve-invariant
  cardinality is not load-bearing for anything, so the cleanest fix is to delete the "Checked by" entry for
  that row (leave it blank or `—`), matching §3.3's own rule that "the count exists only so a reader can see
  the shape". Adding a `V-22` is forbidden by the brief and unnecessary.
- **6.7 A-97/A-100 (KEEP, no instrument).** §16.2's two-domain definition is a definitional set, not a
  derived cardinality; §16.2 itself declares the instrument (a membership check over two finite literal
  sets) and its normalization key. Its counts were independently confirmed read-only. No check row is
  needed or recommended.
- **6.8 A-65, A-89, A-40, A-42, A-43, A-46, A-87 (KEEP, unbound).** These are `MEASURED` statements about
  the base or a preserved fixture rather than assertions about this revision's closure. The contract's
  `UNBOUND_ASSERTIONS` list is reported exactly; I do not recommend adding instruments for them, because a
  measurement is not a derived fact and inventing a check row for each would violate the brief's
  no-new-check rule and would add prose where none is warranted.

## 7. YAGNI summary — what can be deleted outright with no loss

Stated plainly, as the brief requires:

1. **§3.2 L184–187** (the dropped-artifact list) — delete outright. Its live content (nothing dropped from
   `TABLE-NODES`; anchor set is a constant; no in-anchor manifest; no hybrid artifact) is owned by
   `TABLE-NODES`, `TABLE-EDGES`, §9.1, `I-5` and `I-7`. No count, predicate, code, gate row or check
   consumes it.
2. **The duplicate numeric restatements** at §3.2 L182 ("twelve"), §4.1 L232 ("nine rows"), §4.3 L263
   ("Ten rank groups"), §4.5 L328 ("three rows"), §13.1 heading L971 ("29 codes"), §15 L1134 ("`V-1`…`V-21`")
   and §17's four parenthetical row counts — delete the numbers, keep the nouns and the section pointers, or
   replace each with "the count is derived from TABLE-*". Zero normative content lost: each number survives
   once in §3.3 with its checker.
3. **§2.2 L132's `(§11.3)`** — replace with the two sections that actually hold the claim.
4. **§1.1 row 3's two `§11.4` citations and row 13's `(§15)`** — delete/repoint; they are navigation for a
   reader, not authority, and they currently point at the wrong place.
5. **§3.3 L193–194's blanket checker claim** — replace with the per-row column that already exists.
6. **§8.3 L518's "17-field"** — delete the literal; keep the byte total and point at §8.2.
7. **§9.1/§9.3/§4.4 over-broad completeness clauses** — narrow rather than delete, because each clause has
   a true core.

I do **not** recommend deleting: the `P1`…`P25` predicate table, the code table, the edge/non-edge tables,
the gate table, §12.4's structural privacy proof, §12.6's scope paragraph, or §16.2's closure domains.
Each is load-bearing for a named check, a named code, or an external obligation, and §12.6's and §16.2's
apparent length is exactly the disclosure that closed `MB-13` and `MB-11`.

---

## TALLY

| Metric | Count |
|---|---|
| `TOTAL` | **104** |
| `KEEP_COUNT` | **93** |
| `REWRITE_COUNT` | **10** (A-10, A-12, A-18, A-25, A-30, A-41, A-52, A-68, A-69, A-92) |
| `DELETE_COUNT` | **1** (A-17) |
| `UNBOUND_ASSERTIONS` | **2** — A-65 (§10.4 L787), A-89 (§14.4 L1116) |

93 + 10 + 1 = 104. ✓

`UNBOUND_ASSERTIONS` (exact list, `AUTHORITATIVE_SOURCE = NONE` and no mechanical check):

1. **A-65** — §10.4 L787–788: "`MEASURED` at this base: no generation has ever run, so **zero** ids are
   consumed and every future generation is the first."
2. **A-89** — §14.4 L1115–1118: "`derive_target_safety_state` — which returns `VALIDATED` only when every
   required check is `PASS` — can never return `VALIDATED` in A′."

---

## VERDICT

`NR4_BLOCKED_WITH_COMMENTS`

None of the ten `REWRITE` items or the one `DELETE` item is a blocker: the specification's normative model
is internally consistent at this base, every declared echo in §3.3 is numerically correct against the table
it names, every predicate maps to exactly one code and every code to exactly one predicate, the graph is
rank-consistent, `V-16`'s no-self-reference rule is stated in both §8.6 and §3.1, and the external closure
counts (`227`, `18`, `13`) verify read-only against the documents the spec names. The blocking-classes the
brief anticipated — a stale numeric literal, a table count that disagrees with the enumerated set, a
missing consumer, a broken placeholder check — are **not** present. What remains is normalization debt of
exactly the kind this lane was chartered to inventory: one live dead cross-reference (`§11.3`), one false
blanket checker attribution (§3.3's `V-11` claim), one false checker for the invariant cardinality, one
unbound `identity.json` field count, one falsified renderer-closure sentence, two over-broad completeness
clauses, and a large volume of redundant-but-correct numeric echo. All are locally and deterministically
fixable, mostly by deletion.

## NON_ACTIVITY

I edited no file other than
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/NR4-normalization-yagni-assertion-inventory.md`.
I made exactly one `git add` of that one path and exactly one `git commit` on
`agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR4`. I pushed nothing. I wrote no other
branch, tag, ref, worktree or stash. I spawned no children and delegated no work. I did not modify the
subject specification, any other document, or any code file; every repository read cited above was
read-only. I created no new artifact besides this memo.
