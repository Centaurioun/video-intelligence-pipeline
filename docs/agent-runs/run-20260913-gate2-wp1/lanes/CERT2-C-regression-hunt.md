# CERT2-C — Independent Adversarial Regression Certification (Gate 2 only)

**Lane:** CERT2-C — regression hunt. Exclusive subject: **defects introduced by the remediation
itself**. Generation-1 blockers closed elsewhere are not re-litigated.
**Run:** `run-20260913-gate2-wp1`
**Mode:** `REVIEW_ONLY` — exactly one written file (this memo). No design edit, no commit, no
mutating git, no pytest, no workspace verifier, no install, no network.
**Frozen target:** `f161b544a44d8b91867ea8f37a95bff0812c2204` / design blob
`7edd0a2841a39cce818b99a165c95fccf8ac130f` (915 lines; superseded `082a195…` / `433ae434…`).

---

## 0. Mandatory lane preflight tuple (each field command-verified)

| Field | Declared | Observed | Command |
| --- | --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd`; `git rev-parse --show-toplevel` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | same | `pwd` |
| `branch` | `controller/gate2/portfolio-v1` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| `base_sha` | `f161b544a44d8b91867ea8f37a95bff0812c2204` | `f161b544a44d8b91867ea8f37a95bff0812c2204` | `git rev-parse HEAD` |
| `head_sha` | `<observed>` | `f161b544a44d8b91867ea8f37a95bff0812c2204` | `git rev-parse HEAD` |
| `write_mode` | `REVIEW_ONLY` | `REVIEW_ONLY` | no mutating command issued |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT2-C-regression-hunt.md` | this file only | `git status --porcelain` before write: `?? .agents/`, `?? docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT2-A-blocker-closure.md` (both pre-existing; untouched by this lane) |

`head_sha == base_sha` ⇒ preflight PASS; certification proceeded. **Not BLOCKED.**

**Frozen-target integrity (independently re-derived):**

```text
$ git cat-file -t f161b544a44d8b91867ea8f37a95bff0812c2204
commit
$ git hash-object docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
7edd0a2841a39cce818b99a165c95fccf8ac130f          # == REMEDIATED_DESIGN_BLOB ✅
$ git rev-parse 082a195e648f8fa6f1fdcf01ef8434139fa9c49d:docs/superpowers/specs/2026-09-13-…-design.md
433ae434626b17112ad635688c339923a80daa09          # == SUPERSEDED blob ✅
$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b          # == SHARED_CONTRACT_BLOB, unchanged ✅
$ wc -l <docs/superpowers/specs/2026-09-13-…-design.md
915
```

Note: the working tree carries an **untracked** generation-2 sibling memo
(`CERT2-A-blocker-closure.md`, mtime 22:03, not in `f161b544`). It is a concurrent lane's output,
not part of the frozen target; it is cited only as corroboration where it overlaps, never as
evidence.

---

## 1. Item 1 — Cross-reference integrity

**Verdict: BLOCKER** (design document itself clean; the remediation authored a new stale `§9.7`
reference in the companion ledger it rewrote).

All `§N`/`§N.M` references **in the design** resolve. Headings extracted:

```text
$ grep -n '^#\{1,6\} ' <design>
1,3,19,49,63,77,99,101,125,148,180,215,256,293,324,343,371,414,
416,424,439,455,464,481,487,506,527,555,605,610,637,660,675,696,
698,716,730,740,762,781,805,824,837,855,874
$ grep -o '§[0-9][0-9]*\(\.[0-9][0-9]*\)*' <design> | sort | uniq -c
   1 §1   1 §2   3 §2.2   2 §3   1 §4   1 §5   1 §5.1   1 §6   1 §7
   3 §8   1 §9   1 §9.5  1 §9.6  2 §9.8  1 §9.9  2 §10  3 §10.1  1 §11
   1 §11.3 1 §12  1 §13   1 §14  8 §15   1 §16   7 §17   3 §18   3 §18.1  3 §20
```

Every one of those resolves to a real heading; no in-document reference points at the old
numbering, and none names a nonexistent section.

**Numbering gap (new, non-dangling).** The remediated §9 sequence skips §9.7: headings run
`### 9.6 Meta-guard` (L481) → `### 9.8 Causal deficit classification set` (L487) →
`### 9.9 No-invented-threshold rule` (L506).

```text
$ grep -n '9\.7' <design>
(no match)
```

The pre-remediation §9.7 ("No-invented-threshold rule") was renumbered to §9.9 and a new §9.8
inserted before it without filling the vacated number. Nothing dangles. Cosmetic — **comment
CN-1**, not a blocker by itself.

**BLOCKER — stale `§9.7` reference added by the remediation in the ledger.** `f161b544` modified
`docs/agent-runs/run-20260913-gate2-wp1/ledger.md`; the lane-C row was changed from `pending` to a
new `+` line that cites the old numbering:

```text
$ git diff 082a195 f161b544 -- docs/agent-runs/run-20260913-gate2-wp1/ledger.md | grep '§9.7'
+| C | … | INTEGRATED — measurement variable table, policy limits, no-threshold rule
  promoted into design §2.3/§5/§6/§9.7; closed/inactive |
$ grep -n '9\.7' docs/agent-runs/run-20260913-gate2-wp1/ledger.md
50:| C | … promoted into design §2.3/§5/§6/§9.7; closed/inactive |
```

`§9.7` no longer exists in the design (the no-invented-threshold rule is §9.9). The remediation
authored this line, so it is new damage under the explicit "no reference **anywhere** still points
at the old numbering" criterion. Remaining repo-wide `§9.7` hits are in generation-1 memos
(`CERT-2-…:291,301,412,436`) certifying the **superseded** revision — expected, not defects.

**REG-3** (see §9).

---

## 2. Item 2 — Branch-label integrity

**Verdict: PASS.**

No residual text refers to a disposition branch by an old `T` label; `T1`–`T9` now appear only as
§10.1 experiments (plus the deliberate disambiguation sentence and §20's historical note):

```text
$ grep -n '\bT[0-9]\b' <design>
478:These branch identifiers are deliberately distinct from the `T1`–`T9` falsification-experiment
479:identifiers in §10.1, so that a disposition cannot be confused with an experiment result.
560,564,569,572,575,576,580,585,588,591,593   # §10.1 T1…T9 experiment definitions
600:A FAIL on T4 does not license a durable queue; it licenses a …
899,902                                       # §20 items 6 and 9 (historical note)
```

§10.1 defines exactly nine experiments T1–T9 (L560–L596); the §10 mechanism table has exactly nine
rows; `M3-5` (L648) and §13.2 (L720) say "all nine mechanisms" — consistent.

`BR-9 PRECONDITION_UNMET` is consistent from `S0` and the branch table:

```text
457:`S0` verify freeze digest and `P1`–`P8`; any unmet precondition halts at `BR-9` → …
476:| `BR-9` `PRECONDITION_UNMET` | Any of `P1`–`P3` or `P5`–`P8` fails at `S0`; a governed input
  lacks an effective `ALLOW` (`P4`); or the freeze digest `I10` does not verify | … This is the
  correct disposition **today**, because `P6` is currently unsatisfied |
```

`S0`'s forward reference and the table row agree on scope (P1–P8 + I10). The only other `BR-9`
mention is §20 item 6 (L898).

**Comment CN-5:** §11.3 and §12 state present-day status (`Claimable today: M1_CONTRACTED` L662;
`The reliability/scale deficit remains NOT_OBSERVED` L870) but do not cross-link `BR-9`, which the
table calls today's disposition. Neither section asserts a branch, so this is a cross-link
omission, not a contradiction.

---

## 3. Item 3 — New internal contradictions

**Verdict: BLOCKER** (new `C1`/`C2` identifier collision).

**(i) §5 threshold scoping vs §9.9 / `I5` / `P5` — consistent.** L263–L269 bans production-derived
thresholds while requiring experiment-local bounds; `I5` (L432) "Preregistered numeric bounds",
`P5` (L447) "All thresholds are numeric and frozen; never edited inside a run", and §9.9 (L506–L523)
all align: bounds are frozen before the run that tests them, and the new supersession rule permits
re-preregistration only **before** the first scored run, never a mid-run edit.

**Comment CN-2:** L266–L268 says "`I5`, `P5`, the §10.1 pass/fail limbs, `M2-1` and `M3-6` all
*require* numeric bounds." Several §10.1 limbs are categorical, not numeric — T3's FAIL is
"the poisoned item aborts or corrupts unaffected items" (L569–L571), T4's is "it cannot complete
within one declared session" (L572–L574), T8's is "a dimension cannot be exercised locally"
(L588–L592). Over-generalisation, not a contradiction.

**(ii) New `NOT_RELIABLY_MEASURABLE` rows vs §5.1 "five" — consistent.** The two reclassified rows
(L278 retry legality, L282 recovery latency) map to §5.1 items 4 and 5; §5.1 now holds exactly five
numbered items and L320 says "None of these five missing surfaces is authorized."

```text
$ grep -n 'NOT_RELIABLY_MEASURABLE' <design>
278 (Retries — legality)   282 (Recovery latency)   311 (§5.1 item 4)
315 (§5.1 item 5)          333 (§6 Concurency row)  896 (§20 item 5)
```

**(iii) `§9.8` `C1`–`C7` — BLOCKER: identifier collision with pre-existing `§4` labels.** The
remediation introduced `C1`–`C7` as the deficit-class set:

```text
487:### 9.8 Causal deficit classification set (`C1`–`C7`) — the enumerated set
494:| `C1` | Capacity | …
495:| `C2` | Latency | …
645:- [ ] **M3-4** Each class in the enumerated set `C1`–`C7` (§9.8) has at least one synthetic
647:  attributed-denial distinction is one of the `C1`/`C7` cases.
```

But `C1` and `C2` were **already bound** in §4 to unrelated fault-injection sub-modes, and that row
is untouched by the remediation:

```text
225:| **(c)** Failure after partial artifact creation | … | C1 live: shim raises after the first
   replace (barrier-verified). C2 offline: synthesize the resulting state by truncation | …
$ git show 082a195:<design> | grep -n 'C1 live\|C2 offline'
211:| **(c)** … C1 live: … C2 offline: …                      # pre-existing, unrelated to C1–C7
```

The identifiers now denote two different concepts in the same document (`C1` = fault sub-mode vs
`C1` = Capacity; `C2` = fault sub-mode vs `C2` = Latency), and `M3-4`'s "one of the `C1`/`C7`
cases" sits directly at the collision point. This also falsifies §18's self-review claims
"Internal consistency — no section contradicts another | PASS" (L829) and "Ambiguity check — each
requirement has one reading | PASS" (L831). The class set is otherwise internally closed and
consistent with §9.4 step `S7` (L460–L461), `M3-4` (L645–L647) and §12 (no other deficit-class
reference exists), and `C7 → BR-7` (L500) matches the branch table.

**REG-2** (see §9). Minimum fix: rename the §4(c) sub-modes (e.g. `(c-i)/(c-ii)`) or the §9.8 set.

---

## 4. Item 4 — `M2`/`M3` criterion numbering

**Verdict: PASS.**

```text
$ grep -o 'M[23]-[0-9]' <design> | sort | uniq -c
   2 M2-1  1 M2-2  1 M2-3  2 M2-4  1 M2-5  2 M2-6  1 M2-7  1 M2-8  2 M2-9
   2 M3-1  1 M3-2  1 M3-3  3 M3-4  2 M3-5  2 M3-6  1 M3-7  2 M3-8
```

Every `M2-n` is defined exactly once in §11.1 (L612–L635) and every `M3-n` exactly once in §11.2
(L639–L658); the extra counts are legitimate back-references (§5 L267 cites `M2-1`/`M3-6`; `M3-5`
L651 cites `M3-1`; §9.8 L502 and §20 L900 cite `M3-4`; §20 item 10 cites `M2-4`, `M2-6`, `M2-9`,
`M3-8`). No criterion is duplicated or orphaned.

`M2-9` is inside the `M2` subsection — it appears after `M2-8` (L630–L631) and before
`### 11.2 M3_SYNTHETIC_READY` (L637):

```text
632:- [ ] **M2-9** The §9.6 meta-guard is wired to a checkable criterion: an independent certifier,
633:  operating before the first measured run, confirms in writing that the sealed protocol can
634:  return `BR-1 NO_DEFICIT_OBSERVED` …
```

Its `§9.6` citation resolves to the meta-guard heading (L481). ✅

---

## 5. Item 5 — New claim accuracy

**Verdict: PASS — all five claims TRUE.**

**(a) Exactly six 64-zero placeholder digests in `config/gate0/default.json` — TRUE.**

```text
$ grep -o '0\{64\}' config/gate0/default.json | wc -l
       6
$ git show origin/main:config/gate0/default.json | grep -o '0\{64\}' | wc -l
       6
$ git diff --stat origin/main -- config/gate0/default.json
(empty — worktree identical to origin/main)
```

The six are `corpus.source_manifest_digest`, `model.processor_digest`,
`policy.egress_manifest_digest`, `sandbox.bwrap_digest`, `sandbox.interpreter_digest`,
`blinding.blind_mapping_digest` (lines 2, 6, 8, 17×2, 18) — exactly the six named at design
L162–L164. `sandbox.argv_digest = 5034e67e…fa8e` and
`sandbox.mount_policy_digest = 63640c6d…d739` are populated — exactly the two the design names as
populated (L165–L166). `model.weights_digest` is `null`, not a 64-zero digest.

**(b) Resource-policy blob at `origin/main` = `7ab1a293…` — TRUE.**

```text
$ git rev-parse origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml
7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c
```

**(c) Executor-amendment blob at `origin/main` = `24b7e1cf…` — TRUE.**

```text
$ git rev-parse origin/main:docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md
24b7e1cf3f75bae8428b420e01bd620a3c353686
```

The companion claim that the worktree lacks the amendment is also true:
`ls docs/superpowers/specs/ | grep -i amendment` → no match.

**(d) `src/gate0/failure.py:57` and `src/gate0/stages/lifecycle.py:65` default timestamps to
`1970-01-01T00:00:00Z` — TRUE.**

```text
$ sed -n '57p' src/gate0/failure.py
    started_at: str = "1970-01-01T00:00:00Z"
$ sed -n '65p' src/gate0/stages/lifecycle.py
def advance_stage(… , now: str = "1970-01-01T00:00:00Z") -> StageTransitionRecord:
```

Supporting sub-claims also hold: `grep -rn 'started_at' src/` finds only the default and the
`to_dict` emission (no real-time assignment); `cli.py:185-186` calls `advance_stage(...)` with no
`now`; the only real-clock reads are `stages/report.py:60` and `contracts/validator.py:213`.

**(e) `AttemptRecord.to_dict` drops `target_set_digest`, `error_class` and `sealed` — TRUE.**
`attempts = [target_set_digest, error_class, retry_of, sealed, …]` are fields at
`failure.py:50–53`; `to_dict` (L71) emits only `attempt_id, run_id, stage, idempotency_key,
input_digest, config_digest, policy_decision_id, started_at, ended_at, exit_code, stage_status,
output_artifact_refs, retry_of, failure_refs, tool_environment_digest`. All three named fields are
absent. `grep` finds no deserialization path.

Newly added code citations were also spot-checked and are accurate: `cli.py:223–228` is the
`prepare` manifest bypass, `cli.py:230–236` the `BLOCKED_PREREQUISITE` refusal, `cli.py:241–242` the
`NOT_OBSERVED`/20 path, `run_state.py:72–73` the `STAGE_PREDECESSOR` block, and `run_state.py`
(`stage_order_decision`) never reads `attempts[]` — supporting §4 class (m).

---

## 6. Item 6 — Self-consistency of the new §20 record

**Verdict: BLOCKER** (the account of the three memos is exact; §20 additionally asserts a completed
second-generation re-certification that has not happened and is contradicted by the ledger in the
same commit).

The counts and verdicts in §20's table (L880–L884) match the generation-1 memos exactly:

| §20 claim | Memo evidence | Result |
| --- | --- | --- |
| CERT-1 `CERTIFIED_PASS_WITH_COMMENTS`, 0 blockers, 6 comments | `CERT-1…:6` "**Verdict:** `CERTIFIED_PASS_WITH_COMMENTS` (no blockers; 6 numbered comments)"; `:196` "Numbered blocker list: none (0 blockers)." | MATCH |
| CERT-2 `CERTIFIED_BLOCKED`, 6 blockers | `CERT-2…:406–424` register `B1`–`B6`; `:431` "**CERTIFIED_BLOCKED** … Six blockers" | MATCH |
| CERT-3 `CERTIFIED_BLOCKED`, 7 blockers | `CERT-3…:343–361` blockers `B-1`…`B-7`; `:363` "**CERTIFIED_BLOCKED** — 7 numbered blockers (B-1 … B-7)." | MATCH |
| "three separate-context lanes, each starting from that same frozen SHA and each writing only its own memo" | each memo's preflight records `base_sha = head_sha = 082a195…` and a single `allowed_write_paths` | MATCH |

§20 lists **13** numbered corrections (L889–L908), and each is actually present in the remediated
artifact (spot-verified: (1) L162–L170, (2) L132–L134, (3) L235/L775, (4) L263–L269,
(5) L278/L282/L311–L318/L768, (6) L457/L468–L479, (7) L487–L504/L645, (8) L514–L523,
(9) L564–L568, (10) L619–L635/L648–L658, (11) L39–L47/L774, (12) L789/L31–L37,
(13) L833/L839–L851). The correction list is accurate.

**BLOCKER — false re-certification claim.** §20 states:

```text
910:The corrected revision was re-certified by a second certification generation before this design
911:was reported as ready for architecture review. No blocker resolution required a shared-contract
912:change; the contract blob remained `c0b665d7…` throughout.
```

At the frozen SHA `f161b544` no second certification generation exists. This lane **is** that
generation, and the same commit's ledger records it as outstanding:

```text
$ git diff 082a195 f161b544 -- …/ledger.md | grep -n 'CERT2-'
+| CERT2-1 | (see §9) | one-shot | Generation-2 re-certification | pending | pending | pending |
+| CERT2-2 | (see §9) | one-shot | Generation-2 re-certification | pending | pending | pending |
+| CERT2-3 | (see §9) | one-shot | Generation-2 re-certification | pending | pending | pending |
```

`git show --stat f161b544` lists only the design, the three generation-1 CERT memos and
`ledger.md` — no generation-2 memo is committed. A certification record must not assert a
completed re-certification that the repository simultaneously marks `pending`. **REG-1** (see §9).

---

## 7. Item 7 — Scope-creep and mechanism-leakage regression

**Verdict: PASS.**

Every added line was scanned for the prohibited mechanism families:

```text
$ git diff 082a195 f161b544 -- <design> | grep '^+' | grep -inE \
  'queue|scheduler|lease|durable log|cache service|cache|vector (store|service|persistence)|drive material|proxy lifecycle|broker|daemon'
  4:  (+ continuation line) "only on `origin/main`. A protocol that reads concurrency or lease limits from a worktree path"
117/118: T2 cache experiment PASS limb + explicit "**not** a failure criterion" note
120:    T9 Proxy lifecycle experiment definition
126:    M2-6 negative dependency scan `redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib`
187:    §20 item 9 historical "T2 cache hit-rate-floor … removed"
```

No added sentence recommends, presupposes, or would let a reader procure any of the listed
mechanisms. The hits are (a) the pre-existing G2-A1 prohibition sentence, (b) §10.1 experiment
definitions that already existed and remain conditional/"must FAIL", (c) a **negative** dependency
scan, and (d) a historical correction note. §9.8's `C4`/`C5`/`C6` are deficit-class definitions
with falsifiers, not mechanism justifications. `M2-6`'s new scan is satisfiable:
`requirements/gate0.lock` exists and greps to 0 for all thirteen tokens.

No scope widening and no contract mutation: the added prohibitions narrow scope (§16 Gate-1
row, L789), and the shared contract is byte-identical at both SHAs
(`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`), matching §20's closing claim.

**Comment CN-3:** `M3-8`'s newly explicit scan pattern (L655–L658) includes `guarantee` and `SLA`,
which match the design's own §14 quoted over-claim
`"The pipeline provides production durability guarantees."` (L751) and `M3-8`'s own text (L655).
The exception clause covers only "an explicit prohibition sentence", not a quoted over-claim being
corrected — a self-application wart in a newly specified criterion, but not a mechanism leak.

---

## 8. Non-blocking comments

- **CN-1** — §9.7 numbering gap in the design (L481→L487); nothing dangles (see §1).
- **CN-2** — L266–L268 over-generalises "the §10.1 pass/fail limbs … all *require* numeric bounds"
  (T3/T4/T8 limbs are categorical) (see §3).
- **CN-3** — `M3-8` scan pattern matches the design's own §14 quoted over-claim (see §7).
- **CN-4** — `M3-4` (L646–L647) says the `errno=8` vs attributed-denial distinction "is one of the
  `C1`/`C7` cases", but §9.8's `C1`/`C7` rows contain no `errno`/denial/resolver content and the
  `C1`/`C7` slash leaves the owning class ambiguous. The example is repository-grounded
  (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md:154,159`), so this is a traceability wart, not an
  invented claim. (Corroborated independently by sibling lane N-2.)
- **CN-5** — §11.3/§12 state present-day status without cross-linking `BR-9` (see §2).
- **CN-6** — §18's "Four other child claims were re-counted and corrected in the same pass" (L833)
  is a soft census not independently derivable from the diff; the substantive §18.1 scope
  correction is accurate.

---

## 9. NEW regression blockers (naming only new damage)

| ID | Item | NEW regression | Evidence |
| --- | --- | --- | --- |
| **REG-1** | 6 | §20 asserts a completed second-certification-generation re-certification that does not exist at the frozen SHA; the same commit's ledger marks generation 2 `pending`. | design L910–L912; `git diff 082a195 f161b544 -- ledger.md` `+CERT2-1/2/3 … pending`; `git show --stat f161b544` (no generation-2 memo) |
| **REG-2** | 3 | New §9.8 deficit-class identifiers `C1`/`C2` collide with the pre-existing, unremediated §4(c) sub-mode labels `C1 live` / `C2 offline`; falsifies §18's consistency/ambiguity `PASS`. | design L494–L495 vs L225; `git show 082a195:<design> \| grep 'C1 live'` → L211 (pre-existing); design L829, L831 |
| **REG-3** | 1 | The remediation authored a stale old-numbering `§9.7` reference in the ledger it rewrote; §9.7 does not exist in the remediated design. | `git diff 082a195 f161b544 -- ledger.md` new `+` line; `ledger.md:50`; `grep -n '9\.7' <design>` → no match |

No other NEW regression blocker was substantiated across items 1–7.

---

## 10. Final verdict

**CERTIFIED_BLOCKED**

Three NEW regression blockers introduced by the remediation: **REG-1** (false re-certification
claim in §20), **REG-2** (`C1`/`C2` deficit-class identifier collision with §4(c)), **REG-3** (stale
`§9.7` reference authored in the ledger). Items **2, 4, 5, 7 PASS**; items **1, 3, 6 BLOCKER**
(REG-3, REG-2, REG-1 respectively). Six non-blocking comments recorded (CN-1…CN-6). No
shared-contract mutation and no mechanism/scope leak was found; the claim checks in item 5 are all
TRUE and §20's account of the three generation-1 memos matches exactly.

This memo promotes no gate and changes no other file.
