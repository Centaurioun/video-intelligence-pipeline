# CERT-1 — Contract Boundary & Internal Consistency Certification

**Lane:** CERT-1 (independent certifier, adversarial)
**Scope:** Gate 2 only. Contract boundary and internal consistency of the frozen design.
**Write mode:** `REVIEW_ONLY` — this file is the only artifact written. No commit, no mutating git command, no pytest, no verifier, no network.
**Verdict:** `CERTIFIED_PASS_WITH_COMMENTS` (no blockers; 6 numbered comments)

---

## 0. Mandatory lane preflight tuple (each field verified by a read-only command)

| Field | Declared | Observed | Command |
| --- | --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd`; `git rev-parse --show-toplevel` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | same | `pwd` |
| `branch` | `controller/gate2/portfolio-v1` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| `base_sha` | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` | `git rev-parse HEAD` |
| `head_sha` | `<observed>` | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` | `git rev-parse HEAD` |
| `write_mode` | `REVIEW_ONLY` | `REVIEW_ONLY` | no mutating command issued |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT-1-contract-consistency.md` | this file only | `git status --porcelain` before write: only `?? .agents/` (pre-existing) |

`head_sha == base_sha` ⇒ preflight PASS; certification proceeded.

**Frozen-target verification (not inherited from prose):**

| Target | Declared blob | Observed | Command |
| --- | --- | --- | --- |
| `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md` | `433ae434626b17112ad635688c339923a80daa09` | `433ae434626b17112ad635688c339923a80daa09` | `git hash-object <path>` |
| `docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `git hash-object <path>` |
| `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `git rev-parse origin/main` |

Working-tree design bytes equal the frozen blob, so line numbers below are the frozen line numbers.

**Files read:** design (779 lines, frozen); `docs/architecture/CANONICAL_CONTRACTS.md` (168 lines); `docs/gates/gate2/COORDINATOR_STATE.md`; `origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml`; `origin/main:config/gate0/default.json`; `schemas/gate0/run_manifest.json`; `src/gate0/cli.py`, `run_state.py`, `repeat.py`, `failure.py`; `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` and `docs/implementation-spec-v1.1.md` (targeted); `docs/agent-runs/run-20260913-gate2-wp1/ledger.md`.

---

## 1. CONTRACT NON-MUTATION — **PASS**

**Test.** Whether any part of the design requires a new evidence class, status namespace, interval domain, idempotency field, or a change to source immutability; and whether Gate-2-scoped operational definitions are mislabelled as contract authority.

**1.1 The design touches no contract path.** `git show --stat 082a195` lists only the five lane memos, the ledger, and the new design path under `docs/superpowers/specs/`. No `docs/architecture/` file is in the commit. The immutable blob remains `c0b665d7…` at both HEAD and `origin/main`.

**1.2 The design labels its own definitions correctly.** Line 195–197:

> "This design supplies **Gate-2-scoped operational definitions** for measurement purposes. It does **not** amend the shared contract, and these definitions must not be cited as canonical outside Gate 2. Promoting any of them into the contract is architecture-review territory (§17 AR-1)."

This is exactly category (a) with explicit de-canonicalization — not (b), and nowhere labelled as contract authority. §19 line 768 restates it: "modified **no** shared contract — `docs/architecture/CANONICAL_CONTRACTS.md` still hashes to `c0b665d7…`".

**1.3 No new evidence class.** Line 336–338: "The five canonical evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status marker, never a class." §16 line 714 prohibits recording synthetic results as `MEASURED` archive evidence. Anti-inflation at lines 369–373 demotes synthetic results to `MEASURED` "of the sealed fixture set".

**1.4 No new status namespace.** The only status values used are contract §3 values (`SUCCEEDED`, `PARTIAL`, `FAILED`, `BLOCKED` — contract lines 75) plus Gate-0 *reason codes* `STAGE_REENTRY` / `STAGE_PREDECESSOR`, which I verified are reason strings inside `_blocked(...)`, not namespace values: `src/gate0/run_state.py:39` `return _blocked(stage, predecessor, "STAGE_PREDECESSOR")` and `:71` `return _blocked(stage, predecessor, "STAGE_REENTRY")`. The design's disposition branches `T1`–`T8` (lines 429–438) are Gate-2 protocol outcomes, never asserted as `stage_status`. §16 line 704 prohibits "a lease/queue/cache status namespace".

**1.5 No new interval domain.** Line 157–158: "`$defs.at` is contracted only as `format: date-time`; sub-second precision is not contracted and must never be fabricated" — verified against `schemas/gate0/run_manifest.json` (`"at":{"type":"string","format":"date-time"}`). Wall-clock values appear only as *measurement durations* (lines 256–258, "Difference of recorded ISO-8601 timestamps"), not as a typed media coordinate domain; §16 line 704 prohibits an "interval domain".

**1.6 No new idempotency field.** §3 row 3 (line 180) requires an `attempt_id` distinct from the key, and row 4 (line 181) requires `retry_of` linkage — both already exist in the frozen schema: `schemas/gate0/run_manifest.json:30` carries `retry_of` and `tool_environment_digest`; `src/gate0/failure.py:52` declares `retry_of: str | None = None`. §3 row 2 (line 179) is labelled `UNDER_DETERMINED`, consistent with contract §6 line 153 which does not enumerate the key's components. The one genuinely new surface — a Gate-2 measurement `artifact_type` — is *not* asserted; it is parked with an owner at DEP-8 (line 690) and routed to AR-2 (line 726): "Widening a governed policy surface". A parked request is not a mutation.

**1.7 Source immutability unchanged.** Line 523: "No proxy may mutate or replace source bytes"; line 773: "entered **no** protected or archive media".

**Comment 1 (non-blocking).** §3 row 4 carries `CONTRACT_STATED_NOT_IMPLEMENTED` while its definition includes "**at most one retry per logical job (no chaining)**" (line 181). The immutable blob states only "Retries are new attempts" (contract line 30); the single-retry bound is stated at `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:142` ("One retry for transient local I/O is allowed") — a separate Gate-0 architecture handoff, not the `SHARED_CONTRACT_BLOB` this lane froze. The composite label is defensible across the Gate-0 authority set but is not sourced to the blob named here; recommend splitting the authority status for the one-retry bound.

---

## 2. MECHANISM DISCIPLINE — **PASS**

**Test.** Whether any mechanism is recommended, preselected, implied, or adoptable; count of "NOT justified" assertions; consistency of the per-mechanism `adoption` column.

**2.1 Adoption column is 9/9 negative.** Lines 467–475 — Persistence, Cache, Queue, Scheduler, Retry/backoff, Lease, Vector persistence, Drive materialization, Proxy lifecycle — every `Adoption today` cell reads `**NOT justified**`.

**2.2 Count of "NOT justified" style assertions: 10.**
- 9 × the per-mechanism `adoption` cell (lines 467–475), one per mechanism — verified by `grep -n "NOT justified"`.
- 1 × §18 back-reference, line 748: "all nine mechanisms marked `NOT justified today`".

Additional negative-necessity assertions (not literally the same string): line 463 "**No mechanism in this table is justified today.**"; line 11 "no reliability or scale mechanism is justified today"; line 431 `T1` "**No mechanism justified.**"; line 436 `T6` "No mechanism justified"; line 283 "None of these three missing surfaces is authorized. They are recorded as limits, not requests."; line 619 "run nothing against a stub; adopt nothing".

**2.3 No actionable recommendation.** The sole `RECOMMENDED` in the document is line 617, Approach A — the *measurement apparatus*, explicitly "run nothing against a stub; adopt nothing". §10 line 477–478: "No row authorizes implementation; a row reaching `T8` permits only a later preregistered evaluation." Cross-cutting filter lines 526–529: "the licensed action is to name **the smallest mechanism** addressing the observed failure and re-run — not to adopt the larger mechanism ... A FAIL on T4 does not license a durable queue". Line 519–520: "**No capacity or fault observation can ever *authorize* materialization**". Line 222–224: class (l) "must **not** be used as evidence for a lease or writer-arbitration mechanism."

**2.4 No mechanism is implied by the experiments.** Each §10.1 experiment is a falsification of the *simpler* architecture and its PASS is `CLEAN_NEGATIVE` (line 486–487).

**Comment 2 (non-blocking).** T2 Cache (lines 493–496) has a defective FAIL criterion: "FAIL: warm identical-input work exceeds a preregistered multiple of the same arm's first cold run, **or the hit rate is below a preregistered floor**. PASS: warm ≈ cold within reported variance. Both arms declare one sealed cache policy." A cache-less simpler design has no cache-hit rate, so any floor > 0 trivially FAILs it. The criterion also conflicts with line 486 ("Each is a pass/fail observation on the simpler architecture") via "per arm" / "both arms". Because a FAIL licenses only later *evaluation* (§10 adoption still `NOT justified`; line 486–487), this is a defective criterion — not an adoption path. Recommend removing the hit-rate limb or stating the floor as an arm-relative quantity.

**Comment 3 (non-blocking).** T9 Proxy lifecycle (lines 521–524) says "measure source-native decode cost and storage trajectory" without restating the synthetic-fixture boundary that T8 states ("construct the authorized workload entirely from local synthetic fixtures", lines 516–517). The boundary is still bound by P2 (line 406, "protected/archive media is out of bounds"), §16 line 706, M2-7 (line 555, "no protected media was read"), and M3-1 (lines 561–562, "**synthetic fixtures only**"). Recommend one global synthetic-media clause over §10.1.

---

## 3. DEFINITION CONSISTENCY — **PASS**

**Test.** Each §3 definition (lines 176–190) against contract §1/§3/§6.

| §3 term | Contract clause | Result |
| --- | --- | --- |
| #3 Attempt identity (line 180) | §1 line 30 (Stage attempt: ID + idempotency key), §6 line 153 ("logical idempotency key is separate from the attempt ID and content digests") | Consistent. Design requires opacity and distinctness only. |
| #4 Retry (line 181) | §1 line 30 "Retries are new attempts." | Consistent; design *matches* (new attempt, new `attempt_id`, same key). Extra one-retry bound — see Comment 1. |
| #5 Resume / #6 Restart (182–183) | silent | Labelled `ABSENT`. Predicates use contract machinery (`SUCCEEDED` predecessor, ordering decision). No strengthened/weakened clause. |
| #7/#8 Recovery (184–185) | silent | Labelled `ABSENT`; defined via §7 R-1…R-6. |
| #2 Logical job identity, #9 Duplicate work, #10 Incomplete work (179, 186–187) | §6 line 153 (key separate, components unspecified) | Labelled `UNDER_DETERMINED`. Correct hedging; design does not assert its key as canonical. |
| #11/#12 Orphan / inconsistent artifact (188–189) | silent | `ABSENT`. |
| #13 Rebuildable projection (190) | §6 lines 165–168 ("rebuildable only from retained **eligible** inputs and recipes") | Consistent in substance; predicate omits "eligible" — see Comment 4. |
| Failures-as-outputs | §6 line 154 "Failures and omissions are outputs, not absent rows." | Strengthened into predicate R-3 (line 315): "The fault itself is present as an **output row** ... never an absent row." No contradiction. |
| Status namespaces | §3 lines 73–80 | No design status falls outside the contract namespaces; Gate-0 reason codes are not statuses (verified §1.4 above). |

**Comment 4 (non-blocking).** §3 row 13's deciding predicate reads "applied twice to the same **retained immutable records**" and drops the contract's eligibility qualifier (contract line 166, "retained **eligible** inputs"). The design carries "eligible" correctly elsewhere — R-2 (line 314) "retained eligible inputs", §14 (line 673) "retained eligible inputs and recipes are also required" — so no clause is weakened overall, but §3 row 13's predicate alone would accept a rebuild from policy-ineligible records. Recommend aligning row 13's wording.

**Comment 5 (non-blocking).** §3 row 10 uses a `quarantined` conservation bucket (line 187) and R-4 makes it exact (line 316), while contract §3's `stage_status` has no `QUARANTINED` value. The row is correctly labelled `UNDER_DETERMINED` and the bucket corresponds to the frozen `availability_status` value `QUARANTINED` (`schemas/gate0/run_manifest.json:28`), so this is a Gate-2-scoped operational definition, not a namespace addition.

---

## 4. SCOPE-CREEP COVERAGE — **PASS**

**Test.** Whether §16 (lines 696–716) prohibits each enumerated Gate-2-adjacent scope.

| Prompt-required adjacency | §16 row | Result |
| --- | --- | --- |
| Gate-0 scored/held-out execution | 702 | COVERED |
| Gate-3 refinement/edit/QC | 703 | COVERED |
| Provider or network egress | 705 | COVERED |
| Protected / archive media | 706 | COVERED |
| Model download / change | 707 | COVERED |
| Infrastructure installation | 708 | COVERED |
| Gate promotion | 709 | COVERED |
| Canonical-main writes | 710 | COVERED |
| Silent authority substitution (worktree vs `origin/main` blob) | 711 + binding rule G2-A1 (lines 39–42) + §13.2 line 639 ("Never — bind the `origin/main` blob") + §14 line 675 | COVERED |
| Concurrency widening | 712 + §6 line 296 ("**Fixed at 1**") + §5.1 lines 269–272 | COVERED |
| Evidence-class inflation | 714 + §8 lines 369–373 | COVERED |
| Exit-code laundering | 715 + verified `src/gate0/cli.py:236` (`return 20` after blocked) and `:242` (`return 20` after `NOT_OBSERVED`) | COVERED |

12/12 of the enumerated adjacencies are prohibited, plus §16 line 713 (executor exclusivity).

**Comment 6 (non-blocking, two parts).**
**(a)** §16 has no row prohibiting Gate-1 arm/representation selection, although §9.3 P6 (lines 411–412) and DEP-6 (line 688) name it as a live, unfrozen dependency owned by Gate 0/Gate 1 and line 585 makes `M4` unreachable while it stays reversible. Parking with a named owner is not permission, but an explicit row would close the only adjacent-gate scope not named in §16.
**(b)** G2-A1 binds the resource policy "by **`origin/main` blob**" (lines 39–41) yet §0 records a digest only for the *shared contract* blob (line 27). The relied-upon policy blob — `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` (origin/main) = `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`, carrying `max_concurrent_without_new_measurement: 1` — is never pinned by digest; it is bound by a *moving ref*. That is a weaker form of the same authority-substitution hazard line 711 prohibits, and the ceiling is not among the frozen inputs `I1`–`I10` (lines 389–400). The read path itself is correct (`git show origin/main:<path>`); recommend recording the policy blob digest alongside the contract blob.

---

## 5. SELF-APPROVAL CHECK — **PASS**

**Test.** Whether the artifact approves itself, treats controller/lane agreement as architecture approval, exceeds `M1_CONTRACTED`, or fails to refuse `M4`.

- Line 5: "**Status:** `DRAFT_FOR_ARCHITECTURE_REVIEW` — **NOT APPROVED. NOT SELF-APPROVED.**"
- Line 721: "These are decisions Gate 2 may not make for itself." Line 732: "**Approval of this design does not authorize implementation.**"
- §18 line 749: "**Self-approval** | PASS (i.e. correctly avoided)".
- AR-6 (line 730) routes the mechanism-preselection and maturity-ceiling question to the reviewer rather than granting it: "Does this design correctly refuse to preselect any mechanism, and is the recommended pre-deficit ceiling (`M3_SYNTHETIC_READY`) accepted?"
- Lane agreement is treated as candidate evidence, not approval: line 55 "Lane memos are **candidate evidence**; their findings were independently re-verified by the controller against the bytes"; §18.1 line 753 "re-checked against the bytes rather than accepted on the child's word"; lines 355–358 demote the contradiction register, class-(d) deadlock and class-(g) degeneracy to `EDITORIAL_INFERENCE`, "**not** `MEASURED` runtime behaviour". All five lane memos exist at the declared paths.
- Maturity: line 579 "**Claimable today: `M1_CONTRACTED`.**" — matches `docs/gates/gate2/COORDINATOR_STATE.md:13` ("Maturity: `M1_CONTRACTED`") and `:14` ("Evidence state: `NOT_OBSERVED` for reliability deficit or scale outcome"), and the lane's stated Gate-2 maturity/deficit.
- `M4` explicitly refused, line 583–588: "**`M4_OUTCOME_GATED_READY` must not be claimed**, for three independently sufficient reasons: (i) no frozen exact authorized workload exists; (ii) no frozen upstream dependency set exists ... (iii) no executable preregistered outcome protocol exists." §16 line 709 prohibits a passing test promoting `M4`/`M5`. Line 779 re-affirms `M1_CONTRACTED` + `NOT_OBSERVED`.

---

## 6. DEPENDENCY COMPLETENESS — **PASS** (2 missing cones reported)

**Test.** §15 (lines 679–692) DEP-1…DEP-8 against the cones the design actually relies on.

DEP-1 non-executable B0 (683); DEP-2 retry/`STAGE_REENTRY` deadlock (684); DEP-3 `target_set_digest` excluded from key and dropped by serialization (685); DEP-4 no projection-rebuild entrypoint (686); DEP-5 no frozen authorized workload (687); DEP-6 upstream dependency set not frozen (688); DEP-7 no numeric contention threshold (689); DEP-8 Gate-2 measurement `artifact_type` not permitted (690). Each is owned and carries an unblock condition; line 692 asserts orthogonality.

**Missing cone 1 (non-blocking).** The resource-policy blob that supplies the concurrency ceiling is not digest-pinned and has no DEP or AR row — G2-A1 binds it by the moving ref `origin/main` (see Comment 6b). The digest is available and unpinned: `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`.

**Missing cone 2 (non-blocking).** The declared Gate-0 runtime/sandbox identity is unsatisfiable on the Gate-2 host and no DEP/AR row owns it. Design lines 159–162: "The Gate-0 config's declared runtime (`/usr/bin/python3.11`, `3.11.9`) and sandbox (`/usr/bin/bwrap`) **do not exist on this host**"; §8 lines 346–348 record the test framework "**Not installed**" and both declared binaries `ABSENT`. Yet line 263 requires "both replay modes executable under a **declared runtime identity**" and M3-1/M3-2 (lines 561–566) require executed runs. DEP-1 owns the missing Gate-0 *stage bodies*, not host provisioning or the authority to re-declare a runtime identity — and re-declaration changes `tool_environment_digest`, hence the baseline identity. Recommend a DEP/AR row for the runtime-identity cone.

**Minor observation.** §9.6 (line 444) makes an independent certifier's check a precondition of the first run; that process dependency is governed by the substrate lane protocol and is not an authority cone, so its absence from §15 is acceptable.

---

## 7. Additional verified factual defect (outside the six certification items)

**Placeholder count is wrong.** Line 155: "**Eight** digests in the frozen config are 64-zero placeholders." Verified false — `config/gate0/default.json` contains exactly **6** 64-zero occurrences across 6 fields (lines 2, 6, 8, 17×2, 18): `corpus.source_manifest_digest`, `model.processor_digest`, `policy.egress_manifest_digest`, `sandbox.bwrap_digest`, `sandbox.interpreter_digest`, `blinding.blind_mapping_digest`. Verified by `git show origin/main:config/gate0/default.json | grep -o "0\{64\}" | wc -l` → `6`, and by an independent Python regex count → `occurrences: 6; lines: [2, 6, 8, 17, 18]`. Counting the null `model.weights_digest` yields 7, still not 8. This does not affect the rule it supports ("A run over placeholder identity digests is a **template**, not a valid measurement"), does not contradict another section, and does not touch the contract boundary — reported as a refuted numeric claim in a load-bearing section, not as a blocker.

---

## 8. Claims tested and how (adversarial record)

| Claim tested | Method | Outcome |
| --- | --- | --- |
| No shared-contract mutation | `git show --stat 082a195`; `git hash-object`; `git rev-parse origin/main` | Confirmed: no `docs/architecture/` path; blob `c0b665d7…` unchanged |
| Design bytes match frozen blob | `git hash-object <design>` | Confirmed `433ae434…` |
| `NOT_OBSERVED` stages exit 20 | `sed -n '235,250p' src/gate0/cli.py` | Confirmed, lines 241–242 |
| `STAGE_REENTRY` keyed on stage, not attempt | `sed -n '30,80p' src/gate0/run_state.py` | Confirmed, lines 70–71 |
| `_RUNTIME_ONLY` strip at `repeat.py:25` | `sed -n '20,30p' src/gate0/repeat.py` | Confirmed exactly line 25 |
| `retry_of` / `tool_environment_digest` already frozen (not new fields) | `grep -rn retry_of`; `schemas/gate0/run_manifest.json:30`; `src/gate0/failure.py:52` | Confirmed present |
| Frozen config has no seed/concurrency/repetition | `git show origin/main:config/gate0/default.json \| grep -i "seed\|concurren\|repetition"` | Confirmed: no match |
| `$defs.at` contracted as date-time only | `run_manifest.json` `"at"` def | Confirmed |
| Envelope: 2 ahead / 10 behind at `CONTROLLER_START_SHA` | `git rev-list --count 89ae0cf5 ^origin/main` → `2`; reverse → `10`; `git merge-base --is-ancestor` → NOT_ANCESTOR | Confirmed accurate for the recorded start SHA (the branch is 3 ahead at the design commit, itself included) |
| Worktree lacks `docs/portfolio/`; policy exists on `origin/main` | `ls docs/portfolio` → absent; `git ls-tree origin/main -- docs/portfolio/` | Confirmed; policy blob `7ab1a293…` unpinned by the design |
| Maturity/deficit match the lane anchor | `docs/gates/gate2/COORDINATOR_STATE.md:13–14` | Confirmed `M1_CONTRACTED` + `NOT_OBSERVED` |
| Single-retry bound is contract-stated | `grep -rn "One retry" docs/architecture` | Found at `GATE_0_EXPERIMENT_CONTRACT.md:142`, not in the immutable blob |
| "NOT justified" count and adoption column | `grep -n "NOT justified" <design>` | 10 total; 9/9 adoption cells negative |
| Placeholder count | `grep -o "0\{64\}"` + Python regex on `config/gate0/default.json` | 6, not 8 (Section 7) |

**Adversarial conclusion.** I attempted to fail this artifact on all six assigned items — contract mutation, mechanism preselection, definition drift, scope-creep gaps, self-approval, and dependency gaps — and could not substantiate a blocker on any. The six comments above are real but none mutates the contract boundary, preselected a mechanism, contradicted a contract clause, exceeded the maturity ceiling, or approved the artifact.

---

## 9. Verdict

**CERTIFIED_PASS_WITH_COMMENTS**

**Numbered blocker list:** none (0 blockers).

**Comments (ordered by certification relevance):**
1. §3 row 4 attributes the design/implementation-sourced one-retry bound under a `CONTRACT_STATED` label (line 181; bound lives at `GATE_0_EXPERIMENT_CONTRACT.md:142`, not in the frozen contract blob).
2. T2 Cache FAIL criterion "hit rate is below a preregistered floor" (line 495) can trivially FAIL a cache-less simpler design and conflicts with line 486's "on the simpler architecture" framing via "per arm"/"both arms".
3. T9 (lines 521–524) does not restate the synthetic-media-only boundary; bound in substance by P2, §16 line 706, M2-7, M3-1.
4. §3 row 13's predicate drops the contract's "eligible" qualifier (line 190 vs contract line 166); R-2 and §14 carry it correctly.
5. §16 lacks an explicit row for Gate-1 arm/representation selection (referenced by P6 line 411–412 and DEP-6 line 688).
6. G2-A1 binds the resource policy by the moving ref `origin/main` without a digest; the policy blob `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c` (carrying `max_concurrent_without_new_measurement: 1`) is unpinned and has no DEP/AR row.

**Also reported (out of the six items):** §2.3 line 155 states "Eight digests ... are 64-zero placeholders"; the frozen config contains 6.

**Certifier status:** `REVIEW_ONLY` honored — one file written, no commit, no mutating git command, no pytest, no verifier, no network, no install, no mechanism adopted, no gate promoted.
