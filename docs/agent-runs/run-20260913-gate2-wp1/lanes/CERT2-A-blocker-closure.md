# CERT2-A — Independent Certification: Blocker-Closure Lane (CERT-2 blockers + CERT-1 comments)

**Lane:** CERT2-A — adversarial closure certifier. The assigned job is to **fail** the
remediation, not to ratify it. Every verdict below is grounded in a re-run read-only command
or a quoted byte from the frozen blob.

**Run:** `run-20260913-gate2-wp1`
**Write mode:** `REVIEW_ONLY` — this memo is the only file written by this lane.
**Scope:** close or reopen exactly the six CERT-2 blockers (`B1`–`B6`) and the six CERT-1
non-blocking comments (`#1`–`#6`) against the frozen remediated revision.

---

## 0. Mandatory lane preflight tuple (command-verified)

| Field | Value | Verification command / observed result |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` → same path |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` → same path |
| `branch` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` → `controller/gate2/portfolio-v1` |
| `base_sha` | `f161b544a44d8b91867ea8f37a95bff0812c2204` | declared frozen `REMEDIATED_COMMIT_SHA` |
| `head_sha` (observed) | `f161b544a44d8b91867ea8f37a95bff0812c2204` | `git rev-parse HEAD` → identical to `base_sha`; **head_sha == base_sha → PROCEED** |
| `write_mode` | `REVIEW_ONLY` | one file written; no mutating git, no pytest, no workspace verifier, no install, no network |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT2-A-blocker-closure.md` | this file only (did not exist before this lane) |

**Frozen-target integrity (independently re-derived, not inherited from prose):**

```text
$ git cat-file -t f161b544a44d8b91867ea8f37a95bff0812c2204
commit
$ git show f161b544:<DESIGN_PATH> | git hash-object --stdin
7edd0a2841a39cce818b99a165c95fccf8ac130f          # == REMEDIATED_DESIGN_BLOB ✅
$ git show 082a195e:<DESIGN_PATH> | git hash-object --stdin
433ae434626b17112ad635688c339923a80daa09          # == SUPERSEDED blob ✅
$ git rev-parse f161b544:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse origin/main:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b          # == SHARED_CONTRACT_BLOB, unchanged ✅
$ git show f161b544:<DESIGN_PATH> > /tmp/g2-remediated.md ; wc -l
915
```

All line numbers quoted below are lines of that 915-line remediated blob.
Working-tree state: `git status --porcelain` → only `?? .agents/` (not authored by this lane).

---

## 1. Per-item verdict table

| # | Assignment | Verdict | Substantive or cosmetic |
| --- | --- | --- | --- |
| **B1** | §2.3 "Eight digests" false; truth = six | `RESOLVED` | **Substantive** — count independently re-derived = 6 |
| **B2** | §5 `Retries` = `RELIABLY_MEASURABLE_NOW` contradicts DEP-3 | `RESOLVED` | **Substantive** — row split; predicate inputs re-verified as dropped by `to_dict` |
| **B3** | §9.3 P1–P3/P5–P8 failure at S0 had no terminal branch | `RESOLVED` | **Substantive** — `BR-9` added and wired into `S0` |
| **B4** | §5 "No threshold may appear…" self-contradicted I5/P5/M2-1/M3-6 | `RESOLVED` | **Substantive** — blanket ban replaced by production-derived ban + explicit allowance |
| **B5** | §9.7 insufficient vs iterated re-preregistration | `RESOLVED` | **Substantive** — lineage, limit, and `BR-3` enforcement added |
| **B6** | `M3-4` quantified over an unenumerated deficit-class set | `RESOLVED` | **Substantive** — `C1`–`C7` enumerated; `M3-4` re-pointed to §9.8 |
| **#1** | §3 row 4 mis-attributed one-retry bound to frozen contract | `RESOLVED` | **Substantive** — authority split; bound re-sourced to two named Gate-0 docs |
| **#2** | §10.1 T2 hit-rate-floor FAIL limb defective for cache-less design | `RESOLVED` | **Substantive** — limb deleted, not reworded |
| **#3** | §10.1 T9 omitted T8's synthetic-fixtures-only wording | `RESOLVED` | **Substantive** — boundary clause now present in T9 |
| **#4** | §3 row 13 predicate dropped contract's "eligible" qualifier | `RESOLVED` | **Substantive** — qualifier restored |
| **#5** | §16 had no Gate-1 arm/representation-selection prohibition row | `RESOLVED` | **Substantive** — row added |
| **#6** | G2-A1 bound resource policy by moving ref `origin/main`, no digest; runtime/sandbox identity cone missing from §15 | `RESOLVED` | **Substantive** — both blobs pinned and digests verified; `DEP-9` added |

**Roll-up:** 12 `RESOLVED`, 0 `NOT_RESOLVED`, 0 `PARTIALLY_RESOLVED`, 0 `NEW_DEFECT_INTRODUCED`
on any assigned item. Two **new non-blocking** findings are recorded in §4.

---

## 2. CERT-2 blockers — item-by-item

### B1 — placeholder-digest count — `RESOLVED` (substantive)

**Remediated text (lines 162–170):**

> - **Six** digests in the frozen config are 64-zero placeholders
>   (`corpus.source_manifest_digest`, `model.processor_digest`, `policy.egress_manifest_digest`,
>   `sandbox.bwrap_digest`, `sandbox.interpreter_digest`, `blinding.blind_mapping_digest`).
>   `sandbox.argv_digest` and `sandbox.mount_policy_digest` are **populated real digests**, not
>   placeholders. A run over placeholder identity digests is a **template**, not a valid
>   measurement.
>   *(Correction record: the discovery-lane memo that this claim came from said "eight" and named
>   two populated digests as placeholders. The controller re-counted the frozen config during the
>   certification wave and corrected it; see §20.)*

**Independent re-count (this lane, not inherited):**

```text
$ git show f161b544:config/gate0/default.json > /tmp/g0-default.json
$ python3 - <<'PY'   # walk JSON, regex [0-9a-fA-F]{64}, compare to '0'*64
...
PY
total 64-hex fields: 8
zero-placeholder count: 6
populated count: 2
  ZERO corpus.source_manifest_digest
  ZERO model.processor_digest
  ZERO policy.egress_manifest_digest
  ZERO sandbox.bwrap_digest
  ZERO sandbox.interpreter_digest
  ZERO blinding.blind_mapping_digest
  REAL sandbox.argv_digest         5034e67ec47676b9…
  REAL sandbox.mount_policy_digest 63640c6d0ca8685a…
```

The remediated number (**6**), the named set, and the two named populated digests all match the
independent count exactly. The correction record's provenance claim is also accurate: the source
lane memo still reads "Eight digests … are 64-zero placeholders" and still names
`argv_digest`/`mount_policy_digest` among them
(`C-capacity-measurement-protocol.md:124`, `:389` at `f161b544`). §20 item 1 records the fix.
**Defect removed, not reworded.**

### B2 — `Retries` reliability classification — `RESOLVED` (substantive)

**Remediated text (lines 277–278), the row is now split:**

> | Retries — count and linkage | attempts | Count attempts with non-null `retry_of`, and check the `retry_of` edge resolves to an existing attempt | `RELIABLY_MEASURABLE_NOW` |
> | Retries — **legality** | legality boolean | Evaluate the retry-eligibility predicate per edge | `NOT_RELIABLY_MEASURABLE` — the predicate requires `target_set_digest` and `error_class`, and attempt serialization drops **both** (§15 DEP-3), so legality cannot be re-evaluated from persisted records |

**Independent code verification of the stated reason:**

```text
$ sed -n '70,71p' src/gate0/failure.py
    def to_dict(self) -> dict[str, Any]:
        return {"attempt_id": …, "input_digest": …, "config_digest": …,
                "tool_environment_digest": self.tool_environment_digest}
        # target_set_digest ABSENT; error_class ABSENT; sealed ABSENT
$ sed -n '22p' src/gate0/repeat.py
    return (previous.sealed and candidate.retry_of == previous.attempt_id and
            previous.retry_of is None and previous.error_class == "TRANSIENT_IO" and
            candidate.error_class == previous.error_class and … and
            previous.target_set_digest == candidate.target_set_digest)
```

`can_retry` consumes exactly `sealed`, `error_class`, and `target_set_digest`; `to_dict()` emits
none of the three. A grep for a deserialization path found none — `attempts[]` is written only
(`cli.py:189`) and never reconstructed into `AttemptRecord`. The claimed
`NOT_RELIABLY_MEASURABLE` classification is therefore correct and the residual
`RELIABLY_MEASURABLE_NOW` row is limited to `retry_of` counting/linkage, which *is* persisted.
`§15 DEP-3` was widened to name both dropped fields (line 768); `§5.1` item 4 was added
(lines 311–314); §20 item 5 records it. **Defect removed, not reworded.**

### B3 — `S0` precondition failure had no terminal branch — `RESOLVED` (substantive)

**Remediated text (line 476), new branch `BR-9`:**

> | `BR-9` `PRECONDITION_UNMET` | Any of `P1`–`P3` or `P5`–`P8` fails at `S0`; a governed input lacks an effective `ALLOW` (`P4`); or the freeze digest `I10` does not verify | **No measurement was made and no conclusion follows.** Repair the precondition and re-freeze. This is the correct disposition **today**, because `P6` is currently unsatisfied |

**And (line 457):**

> `S0` verify freeze digest and `P1`–`P8`; any unmet precondition halts at `BR-9` → `S1` execute …

Coverage check against the eight preconditions: `BR-9` names `P1`–`P3`, `P5`–`P8` explicitly, `P4`
by its own clause, and `I10`; `P6`'s "currently unsatisfied" state is consistent with §9.3 P6
(line 448–449). The previously unnameable halt state now has a disposition, and §9.4 routes to it.
The branch is also listed inside §9.5 "every branch is a legitimate result." **No precondition is
left unmapped.**

### B4 — self-contradictory threshold rule — `RESOLVED` (substantive)

**Remediated text (lines 263–269):**

> - **Production-derived** thresholds are forbidden in every Gate-2 protocol and report — no
>   latency, throughput, memory, or cost target derived from production expectation, product
>   requirement, vendor claim, public benchmark, or intuition. This is **not** a ban on
>   preregistered experiment-local bounds: `I5`, `P5`, the §10.1 pass/fail limbs, `M2-1` and
>   `M3-6` all *require* numeric bounds. Such bounds must be declared experiment-local and
>   reversible, must be frozen before the run that tests them, and must never be reused as,
>   promoted to, or read as production targets.

The offending sentence is gone:

```text
$ grep -n "No threshold may appear" /tmp/g2-remediated.md
(no match)
```

The replacement does not merely soften the old wording: it removes the blanket prohibition and
explicitly reconciles the four artifacts the CERT-2 lane cited (`I5` line 432, `P5` line 447,
`M2-1` line 613–614, `M3-6` line 652). A protocol author can no longer cite §5 to omit a bound
that `I5`/`P5` require, nor cite `I5` to include a bound §5 forbids. **Defect removed.**

### B5 — §9.7 insufficient against iterated re-preregistration — `RESOLVED` (substantive)

**Remediated text (lines 514–523), now §9.9's supersession-discipline paragraph:**

> **Supersession discipline (prevents iterated re-preregistration until something fails).** Each
> preregistration carries: a stable `hypothesis_id`; a monotonically increasing `generation`
> number; the exact digest of the generation it `supersedes` (or an explicit null for generation
> 1); the full threshold set of **every** prior generation of that hypothesis; and a mandatory
> `change_reason`. Re-preregistration before the first scored run is permitted **at most once**
> per `hypothesis_id`; after any run of that hypothesis has produced a measurement, revising a
> bound requires a **new** `hypothesis_id` and a recorded rationale that names the prior result it
> is responding to. Every generation count and every superseded threshold remains visible in the
> artifact. A run whose preregistration lineage is incomplete or whose bound changed without a new
> `hypothesis_id` is `BR-3 PROTOCOL_INVALID` and cannot justify a mechanism.

The blocker named two missing properties — **unlimited** re-preregistration and **no supersession
lineage**. Both are now supplied: a hard count limit ("at most once per `hypothesis_id`" before the
first scored run; a new `hypothesis_id` after any measurement) and a full lineage record
(`supersedes` digest, prior-generation threshold set, `generation`, `change_reason`), enforced by a
non-mechanism disposition (`BR-3`). The second door the CERT-2 lane flagged under B5 — re-scoping
"for this workload/protocol/config" — remains independently guarded by §1's rule that a clean
negative "is not a failure of the Gate and is not a reason to widen the workload" (line 84–85) and
by §6's rigged-baseline prohibition (lines 335–339). **Defect removed.**

### B6 — `M3-4` quantified over an unenumerated deficit-class set — `RESOLVED` (substantive)

**Remediated text (lines 645–647):**

> - [ ] **M3-4** Each class in the enumerated set `C1`–`C7` (§9.8) has at least one synthetic
>   positive case and one false-suggestion discrimination case; the `errno=8` versus
>   attributed-denial distinction is one of the `C1`/`C7` cases.

**And §9.8 (lines 487–504)** enumerates exactly seven classes — `C1` Capacity, `C2` Latency,
`C3` Durability/data-loss, `C4` Concurrency/consistency, `C5` Recovery-time,
`C6` Failure-amplification, `C7` Observability — each with an "Establishes when…", a
"Falsely suggested by" and a "Distinguisher" column, closing with "This is the set that `M3-4`
quantifies over." Section-number check: `grep -n "^### 9\."` returns 9.1–9.6, **9.8**, 9.9; the
set is internally closed at seven distinct, non-overlapping classes and the C1–C7 quantifier is
now decidable. The stray `errno=8` clause is a separate, minor traceability wart — see finding
**N-2** in §4 — and does not reinstate B6.

---

## 3. CERT-1 non-blocking comments — item-by-item

### #1 — §3 row 4 mis-attributed the one-retry bound — `RESOLVED` (substantive)

**Remediated text (line 195):** the definition no longer contains "at most one retry", and the
authority column now reads:

> `CONTRACT_STATED_NOT_IMPLEMENTED` for the invariant "retries are new attempts" (frozen contract
> §1). The additional bound "at most one retry per logical job (no chaining), unchanged means same
> input/config/tool/environment digests, target set, and error class" is stated in
> `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` and `docs/implementation-spec-v1.1.md` §6 — a
> **separate Gate-0 authority**, not the frozen contract blob

**Both cited sources independently verified:**

```text
$ sed -n '142p' docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md
inside a frozen run. One retry for transient local I/O is allowed if both
$ grep -n "^## " docs/implementation-spec-v1.1.md      # §6 heading:
183:## 6. Metrics, repeatability, and failure
$ sed -n '210,212p' docs/implementation-spec-v1.1.md
negative evidence. One unchanged retry is allowed only for transient local I/O;
unchanged means same input/config/tool/environment digests, target set, and
error class.
```

The bound is correctly re-sourced, the frozen contract's own clause is correctly quoted, and the
composite `CONTRACT_STATED` label is now split by authority. **Defect removed.**

### #2 — T2 Cache hit-rate-floor FAIL limb — `RESOLVED` (substantive)

**Remediated text (lines 564–568):**

> - **T2 Cache** — identical inputs three times per arm at authorized sample size. FAIL: warm
>   identical-input work exceeds a preregistered multiple of the same arm's first cold run. PASS:
>   warm ≈ cold within reported variance. Both arms declare one sealed cache policy. *A hit-rate
>   floor is deliberately **not** a failure criterion: a cache-less simpler design would fail any
>   positive floor trivially, which would manufacture the deficit the test exists to detect.*

The limb was deleted, not reworded. Residual `hit rate` occurrences are only the explanatory
prohibition note (line 566) and the §20 change record (line 902). **Defect removed.**

### #3 — T9 omitted T8's synthetic-fixtures-only wording — `RESOLVED` (substantive)

**Remediated text (lines 593–594):**

> - **T9 Proxy lifecycle** — on local synthetic fixtures with a declared scaling law, measure
>   source-native decode cost and storage trajectory, ≥3 repetitions. FAIL: decode cost exceeds threshold **and** source-native-only storage exceeds the preregistered budget. …

The clause now mirrors T8's "entirely from local synthetic fixtures with a declared scaling law"
(line 588–589). **Defect removed.**

### #4 — §3 row 13 dropped the contract's "eligible" qualifier — `RESOLVED` (substantive)

**Remediated text (line 204):**

> A declared recipe applied twice to the same retained **eligible** inputs yields byte-identical
> output; and the projection's field set is a subset of the union of its input records' fields.
> "Eligible" is the contract's own qualifier: rebuildability holds only from retained eligible
> inputs and recipes, and policy expiry can make exact rebuildability unavailable.

Contract source confirmed: `sed -n '166p' docs/architecture/CANONICAL_CONTRACTS.md` →
"tables are disposable and rebuildable only from retained eligible inputs and". The predicate now
matches the contract and is consistent with R-2 (line 351) and §14 (line 756). **Defect removed.**

### #5 — §16 had no Gate-1 arm/representation-selection prohibition — `RESOLVED` (substantive)

**Remediated text (line 789), new §16 row:**

> | "Gate 2 selects, freezes, or benchmarks a representation/arm to build a realistic capacity workload." | Gate-1 scope; the representation/arm choice remains reversible (P6, DEP-6) and a Gate-1 winner is `NOT_OBSERVED` |

The row names the crossed boundary (Gate-1 scope), cites the live dependency (`P6`, `DEP-6`), and
states the current evidence status. The previously un-named adjacent-gate scope is now prohibited.
**Defect removed.**

### #6 — G2-A1 bound the policy by a moving ref; runtime/sandbox cone missing from §15 — `RESOLVED` (substantive)

**Remediated text (lines 39–47):**

> > **Binding rule G2-A1.** Every Gate-2 protocol, preregistration, and measurement artifact binds
> > the resource policy by **exact blob digest**, never by worktree path and never by the moving ref
> > `origin/main` alone. The relied-upon policy is
> > `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` at blob
> > `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`; the executor amendment is
> > `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` at blob
> > `24b7e1cf3f75bae8428b420e01bd620a3c353686`. …

**Both newly pinned digests independently verified as correct (a wrong digest here would have been
a new blocker):**

```text
$ git rev-parse origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml
7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c          # ✅ matches design
$ git rev-parse origin/main:docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md
24b7e1cf3f75bae8428b420e01bd620a3c353686          # ✅ matches design
$ git show origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml | sed -n '10,15p'
heavy_local_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
ffmpeg_or_model_heavy_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
```

The digest genuinely carries the `max_concurrent_without_new_measurement: 1` ceiling the design
relies on. The **runtime/sandbox identity cone** is now owned: **`DEP-9`** (line 774) records that
`/usr/bin/python3.11` and `/usr/bin/bwrap` are both measured `ABSENT`, that no Gate-0-comparable
runtime identity can be bound, and that `M2`/`M3` execution has no frozen interpreter, with an
unblock condition. A framing caveat: the pinned blobs remain absent from the Gate-2 branch
(`git cat-file -e f161b544:<path>` → exit 128 for both), but that is the acknowledged envelope
hazard and the design's read path (`git show origin/main:<path>`, re-pinned by digest at each
freeze) is exactly the remedy the comment requested. **Defect removed.**

---

## 4. New findings introduced by the remediation (non-blocking, recorded not reopened)

**N-1 (cosmetic — section numbering gap).** The remediated §9 sequence skips **§9.7**:

```text
$ grep -n "^### 9\." /tmp/g2-remediated.md
439:### 9.3 …
455:### 9.4 …
464:### 9.5 …
481:### 9.6 Meta-guard …
487:### 9.8 Causal deficit classification set (`C1`–`C7`) — the enumerated set
506:### 9.9 No-invented-threshold rule
$ grep -n "9\.7" /tmp/g2-remediated.md
(no match)
```

The pre-remediation §9.7 ("No-invented-threshold rule") became §9.9 and a new §9.8 was inserted
before it, without filling the vacated number. Nothing dangles — no section or criterion cites
§9.7, §20 item 8 correctly says "added to §9.9", and `M2-9` correctly cites §9.6 — so this is a
numbering artifact, not a defect in substance. Recommended: renumber to 9.7/9.8 or state the
reserved gap. Not a blocker.

**N-2 (minor traceability wart).** `M3-4`'s trailing clause (lines 646–647) requires that "the
`errno=8` versus attributed-denial distinction is one of the `C1`/`C7` cases", but §9.8's `C1` and
`C7` rows do not mention `errno=8`, an attributed denial, or a resolver failure. The example is
real and repository-grounded — it traces to `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:154–159`
("`errno=8` must not be silently relabeled as `APP_SANDBOX / DENIED`") and to the child lane memo
`D-evidence-to-mechanism-decision-rules.md:136` (`C2.1 Capacity`) and `:229` (which already carried
the same `M3-4` clause) — but §9.8 dropped the example when it enumerated the classes, and the
`C1`/`C7` slash leaves the owning class ambiguous. An auditor following `M3-4` → §9.8 cannot locate
the case. Recommended: add the example to `C1`'s "Falsely suggested by" cell (matching Lane D's
`C2.1`) and name the single owning class. Not a blocker: the criterion remains satisfiable and
§9.8's "at most one class per deficit / `BR-5`" rule already forbids the ambiguity at run time.

**Observations, not findings (no action requested).**
- §18's self-review row now reads "Four other child claims were re-counted and corrected in the
  same pass" (line 833). The census is soft and not independently derivable from the diff; the
  substantive §18.1 scope correction (lines 839–851) is accurate and the overstatement it removes
  was real. Recorded for transparency only.
- §4's "eight originally named candidate classes" (lines 243, 248) is consistent: classes (a)–(h)
  were the original eight and (i)–(m) are the added five, thirteen in total.

---

## 5. Commands run (read-only; no mutating git, no pytest, no verifier, no network, no install)

```text
pwd ; git rev-parse --show-toplevel ; git rev-parse --abbrev-ref HEAD ; git rev-parse HEAD
git cat-file -t f161b544 ; git log -1 --format='%H %ci %s' f161b544
git show f161b544:<DESIGN_PATH> | git hash-object --stdin
git show 082a195e:<DESIGN_PATH> | git hash-object --stdin
git rev-parse f161b544:docs/architecture/CANONICAL_CONTRACTS.md
git rev-parse origin/main:docs/architecture/CANONICAL_CONTRACTS.md
git cat-file -t c0b665d70b311dd98b7ff9f4f564b2d5750ed17b ; git rev-parse c0b665d7…
git diff --stat 082a195 f161b544 ; git diff 082a195 f161b544 -- <DESIGN_PATH>
git rev-parse origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml
git rev-parse origin/main:docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md
git show origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml | sed -n '1,20p'
git cat-file -e f161b544:<both pinned paths>            # exit 128 → absent on branch, as designed
git show f161b544:config/gate0/default.json > /tmp/g0-default.json
python3 - <<'PY'  # JSON walk + regex [0-9a-fA-F]{64} + '0'*64 comparison  → 8 fields, 6 zero, 2 real
PY
read src/gate0/failure.py:40-71 ; read src/gate0/repeat.py:22
grep -rn "target_set_digest|retry_of|error_class|from_dict|errno" src/ scripts/
git show f161b544:docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md | sed -n '142p'
sed -n '183p;210,212p' docs/implementation-spec-v1.1.md
sed -n '166p' docs/architecture/CANONICAL_CONTRACTS.md
git grep -n -i "errno|attributed.denial|denial" f161b544 -- .
grep -n "^### 9\." /tmp/g2-remediated.md ; grep -n "9\.7" /tmp/g2-remediated.md
grep -n "No threshold may appear|hit rate" /tmp/g2-remediated.md
git status --porcelain ; wc -l /tmp/g2-remediated.md
```

No mutating git command, no `pytest`, no workspace verifier, no install, and no network access
were used by this lane. One file was written: this memo.

---

## 6. Final verdict

**CERTIFIED_PASS_WITH_COMMENTS**

**Numbered blocker list (NEW or UNRESOLVED only): none.**

All six CERT-2 blockers (`B1`–`B6`) and all six CERT-1 comments (`#1`–`#6`) are `RESOLVED` on the
substance, not by rewording: the digest count is independently re-derived as six and matches; the
attempt-serialization defect behind `B2`/`DEP-3` is confirmed in `failure.py:71` against
`repeat.py:22` and the affected row is genuinely weakened and split; the `S0` precondition halt is
genuinely nameable as `BR-9`; the contradictory blanket threshold ban is genuinely removed; the
preregistration lineage is genuinely recorded and enforced; the deficit-class set is genuinely
enumerated; and every newly pinned digest in `G2-A1` is independently verified correct. Two new
**non-blocking** comments are recorded (`N-1` §9.7 numbering gap; `N-2` `M3-4`'s untraceable
`errno=8` clause). Neither licenses a mechanism, changes a contract boundary, or blocks
architecture review.

**Certifier status:** `REVIEW_ONLY` honored — one file written, no commit, no mutating git, no
pytest, no verifier, no network, no install, no mechanism adopted, no gate promoted.
