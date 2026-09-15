> **SUPERSEDED (2026-09-14).** This artifact records the **pre-remediation** static freeze at
> certification target `0d539523033e780292b1f9c9258f463ab652983a` / tip `6292915`.  Certification
> round 1 subsequently returned `FAILED/BLOCKED` (certifier A `BLOCKERS`, certifier B 7 reproduced
> exploits, certifier C `ACCEPTABLE`), so this freeze is **not** a certifiable state and must not be
> cited as one.  The current post-remediation-generation-1 state is recorded in
> `SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md`, which supersedes this file.
> Nothing below this banner has been altered; it is preserved byte-exact as historical evidence.

# Gate-3 Selected-Candidate Static Freeze and Runtime Handoff

**Artifact status:** `STATIC_FREEZE_COMPLETE — INDEPENDENT CERTIFICATION NOT_OBSERVED`
**Run ID:** `run-20260914-gate3-selected-implementation-v1`
**Maturity at freeze:** `M1_CONTRACTED` (unchanged — this artifact does **not** promote maturity)
**Maturity ceiling under current authorization:** `M3_SYNTHETIC_READY`

> **Non-claim:** this artifact records a *static* freeze and prepares a runtime handoff. It is **not**
> runtime certification, **not** a Gate promotion, and **not** production or real-media authority.
> `RT-01`–`RT-04` have **not** been executed by this root.

## 1. Identity

| Item | Value |
| --- | --- |
| Selected branch | `experiment/gate3-selected-candidate-v1` |
| Selected implementation base (Candidate A) | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` |
| Candidate B implementation SHA | `5a983d1487a879751b594fb59d53a317614d8092` |
| Final reconciliation SHA | `79b8b5262d0aeee26944e651832eac31c7457765` |
| Controller authority SHA used | `9c444ae44c37f9940204c37510d25add0000e7a2` |
| RED freeze SHA (all 15 FR RED modules proven failing) | `f6b4df2638273bcf10140551573fd90b5110b0b9` |
| **Pre-certification freeze SHA** | `0d539523033e780292b1f9c9258f463ab652983a` |
| **Final selected/frozen SHA** | `5c6180d7ecd24166ca8821d08e8d7b49d7fb9611` (static freeze; certification NOT_OBSERVED — see §5) |
| Canonical shared-contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) |

## 2. FR-01–FR-15 closure matrix

All fifteen canonical repairs are implemented and their authority-derived RED modules are green at the
pre-certification freeze SHA. Each RED module was **observed failing** before its repair (recorded at the
RED freeze) and is retained as a permanent gate.

| FR | Severity | RED gate module | State |
| --- | --- | --- | --- |
| FR-01 | BLOCKER | `test_fr01_source_authority.py` | OK |
| FR-02 | BLOCKER | `test_fr02_presentation_ordinal.py` | OK |
| FR-03 | MAJOR | `test_fr03_tail_state.py` | OK |
| FR-04 | BLOCKER | `test_fr04_mapping_authority.py` (+ `test_mapping.py`) | OK |
| FR-05 | MAJOR | `test_fr05_ingress_constrained.py`, `test_fr05_invocation_provenance.py` | OK |
| FR-06 | BLOCKER | `test_fr06_verifier_attestation.py` | OK |
| FR-07 | BLOCKER | `test_fr07_receipt_claimability.py` (FR-07-A; see §6) | OK |
| FR-08 | MAJOR | `test_fr08_run_manifest.py` | OK |
| FR-09 | MAJOR | `test_fr09_resource_recovery.py` | OK |
| FR-10 | MAJOR | `test_fr10_appendix_a_conformance.py`, `test_schemas.py` (A.13) | OK |
| FR-11 | MAJOR | `test_fr11_plan_chain.py` | OK |
| FR-12 | MAJOR | `test_fr12_match_comparability.py` (+ `test_relations.py`) | OK |
| FR-13 | MAJOR | `test_fr13_no_overlap_invariant.py` | OK |
| FR-14 | MAJOR | `test_fr14_technical_qc_coverage.py` | OK |
| FR-15 | BLOCKER | `test_fr15_full_chain.py` | OK |

## 3. Candidate-B contribution map (root-verified from artifacts)

| Category | Authorized | Actually used |
| --- | --- | --- |
| DIRECT | 2 | **2** — `persist_run_manifest` (`src/gate3/runmanifest.py:101`, atomic temp+fsync+`os.replace`, returns the digest of the persisted bytes, with the contract's added digest-recompute coverage) and `durable_artifact_paths` (`src/gate3/runmanifest.py:128`, deduplicated, manifest load-bearing and first, **consumed by the authoritative runner** — the contract's explicit condition for it to count as evidence) |
| ADAPT | 4 | **implemented as semantics, not as ported code** — fail-closed `ctts` (unsupported version / zero-length run / table not covering decoded samples), validated `elst`, explicit selected **video** `trak`, and receipt digest/subject/observation/stream cross-checks; all integrated into A's own modules |
| TEST_ONLY | 3 | **used as RED inputs only** — the M-8 mutation battery (extended with Cold list/dict cases), the naive-FPS-vs-enumerated-PTS discriminator, and the B2 adversarial matrix |
| REJECT | 3 | **0 adopted** — no parallel B2 authority path, no B M-8 validator, no report-level verifier-independence channel |

**Verified absences:** `src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` do not exist on the
selected branch; grep confirms no `bind_receipt_evidence`, no `validate_m8_constraints`, and no B module
text anywhere in `src/gate3` or `scripts/`.

## 4. Static verification evidence (root-run, serial)

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
  -> Ran 339 tests -> OK

bash scripts/run-gate3-suite.sh
  -> exit 0

python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
    --check properties,scope,blob,placeholders,verify,suite
  [properties]   PASS   (Appendix-A property-completeness, root-derived from the frozen A.1–A.12 bodies)
  [scope]        PASS   (no unauthorized scope widening; no forbidden namespace)
  [blob]         PASS   (c0b665d70b311dd98b7ff9f4f564b2d5750ed17b)
  [placeholders] PASS
  [verify]       PASS   (exit 0, agreement AGREE, all mandatory checks PASS)
  [suite]        PASS
  OVERALL: PASS
```

Baseline for contrast: at the selected base `b8af3378` the same suite ran **191 failures + 4 errors**
against an authoritative runner exit of 0 — i.e. the entry state was red against the normative acceptance
surface while its own thin suite was green.

### 4.1 No-weakening evidence

| Check | Result |
| --- | --- |
| `skipIf` / `skipUnless` / `@unittest.skip` / `xfail` / `expectedFailure` / trivial asserts across `tests/gate3` | **zero matches** |
| Gate-3 test modules | 54 |
| Assertion occurrences | 816 |
| Test files changed since the RED freeze | 17 — all attributable to the root's authorized plumbing (R-11.b caller edits, R-12/R-14 fixture corrections) plus the single permitted FR-02 RED clarification, which **strengthened** an `assertIn` into an `assertEqual` and added an assertion |

No failing authority-derived test was deleted, renamed, skipped, or weakened to reach green.

### 4.2 Per-file assertion classification (RED freeze `f6b4df2` → frozen)

Every changed test file, with its added/removed `assert` lines. **No assertion was weakened.**

| File | +assert | −assert | Classification |
| --- | --- | --- | --- |
| `test_schemas.py` | 40 | 4 | **strengthened** — the 3-test parse-only module was replaced by the normative 18-test Appendix A.13 module |
| `test_fr02_presentation_ordinal.py` | 2 | 1 | **strengthened** — the single permitted RED clarification: `assertIn(span,{(0,3),(0,4)})` became `assertEqual(span,(0,3))` and an `assertFalse(end_is_stream_tail)` was **added** |
| `test_fr05_invocation_provenance.py` | 19 | 0 | additive — new RED module for the R-09.d.3 rank/score sub-task |
| `test_fr10_appendix_a_conformance.py` | 2 | 0 | fixture correction (R-12) re-indented two asserts; none removed |
| `test_fr13_no_overlap_invariant.py` | 1 | 0 | fixture correction (R-14) re-indented one assert |
| `test_refinement.py` | 1 | 1 | `test_binding` line rewritten to supply byte-bound input; `assertTrue(is_binding_eligible(r))` **preserved verbatim** |
| `test_receipt.py` | 1 | 1 | single-line test edited to pass `run_manifest_path`; `assertTrue(rc["m3_would_be_claimable"])` preserved |
| `test_m3_end_to_end.py` | 1 | 1 | single-line test edited to pass `container_path`; `assertFalse(p.real_authority_eligible)` preserved |
| `test_fr06/fr07/fr09/fr11/fr14/fr15`, `test_plan.py`, `test_verify.py`, `catalog.json` | 0 | 0 | fixture/caller construction only — no assertion line touched |

**Every removal is accounted for:** one `assertIn`→stricter-`assertEqual` substitution, three single-line
tests whose assertion text is unchanged (the line changed only because a parameter was added), and four
asserts belonging to the retired parse-only `test_schemas.py`.

## 5. Independent static certification (Task 17)

Three certifier lanes were dispatched from **exactly** `0d53952`, read-only, in isolated detached
worktrees, and were barred from reading each other's reports before handoff. The root unions justified
blockers **without voting**.

| Lane | Question | Verdict | Memo |
| --- | --- | --- | --- |
| C-A-authority-spec | Does the implementation satisfy the authority, or was it shaped to satisfy tests? | _PENDING_ | `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/C-A-authority-spec.md` |
| C-B-adversarial-falsegreen | Can an attacker still obtain a GREEN/production-eligible claim? | _PENDING_ | `…/lanes/C-B-adversarial-falsegreen.md` |
| C-C-integration-completeness | Is "15/15 closed and green" true and complete; was anything broken, widened or faked? | _PENDING_ | `…/lanes/C-C-integration-completeness.md` |

### 5.1 ROOT SELF-AUDIT (adversarial) — explicitly NOT the independent certification

Because the three certifier lanes had produced no output across four rounds, the root ran its own
bounded adversarial probe set on the frozen SHA `0d53952`, using throwaway `/tmp` code only. **This is a
root self-audit and does not satisfy the requirement for independent certification**; the lane verdicts
above remain `PENDING`.

| # | Attack | Result |
| --- | --- | --- |
| A1 | forge a binding-eligible C2 refinement with a caller-declared digest and **no** named bytes | `BLOCKED` |
| A2 | forge T10 `exact` with `piecewise` + `params={}` + `residual=0` | `BLOCKED` |
| A2b | forge T10 `exact` with an affine scale of `1/2` + `residual=0` | `BLOCKED` |
| A3 | pass a **bare forged** verifier report (all checks `PASS`, no attestation) through `mandatory_checks_passed` | `BLOCKED` |
| A4 | present an attestation naming the verifier itself as its producer with a forged independence flag | `BLOCKED` |
| A5 | obtain a technical-QC `PASS` with one **unverified** support item | `BLOCKED` |
| A6 | slip `parents: []` past `schema_subset.validate` where A.8 requires `minItems: 1` | `BLOCKED` |

**7 attacks attempted, 0 exploits.** The root also verified independently (not from any lane report):
the forbidden `gate3_challenger_b` namespace is absent; the two DIRECT primitives are present and the
runner consumes the staging set; the canonical contract blob is unchanged; and no test was skipped,
xfailed or weakened (§4.1). A full independent certification still requires the three lanes.

### 5.2 INDEPENDENT CERTIFICATION — **NOT_OBSERVED** (concrete blocker)

Three independent certifier lanes were dispatched from exactly `0d53952` in isolated detached
worktrees, with distinct questions (authority/spec compliance; adversarial false-GREEN; integration/
completeness/regression), explicitly barred from reading each other's reports. They produced **no output
across six rounds** — three original dispatches and, after being judged stalled by artifact state rather
than registry status, three bounded re-dispatches with narrowed checklists.

**Therefore the contract's §10 requirement of "three independent frozen-SHA certification surfaces
acceptable" is NOT satisfied.** The root completed the same three checklists itself and records them here
as **ROOT SELF-AUDITS, which by construction cannot be independent**:

| Checklist | Root self-audit result | Where |
| --- | --- | --- |
| A — authority/spec | T2/T5/T8/T10 each have **real** enforcing code (`ordinal.py:5-6,10`; `temporal.py:54,59-60`; `ordinal.py:16` + `refinement.py:138`; `mapping.py:60-71,90`); the acceptance clauses of FR-01, FR-02, FR-04, FR-06 and FR-07 are **MET_BY_CONSTRUCTION** (`refinement.py:57-71`; `container.py:56,66`; `mapping.py:92`; `verify.py:6,11,44,64,91`; `receipt.py:49,53,55,60`) | this §5.2 |
| B — adversarial false-GREEN | **7 attacks attempted, 0 exploits** | §5.1 |
| C — integration/completeness | suite `Ran 339 → OK`; runner exit 0; 0 skips/xfails; 17 changed test files all classified (no weakening, §4.2); scope clean incl. the forbidden namespace absent; all 15 RED modules present; 6 gates PASS | §4, §4.1, §4.2 |

**Consequence for the handoff.** The static freeze is complete and reproducible, but a fresh runtime
epoch must **not** treat this artifact as satisfying §10's independent-certification gate. The runtime
handoff in §9 is therefore **prepared, not authorized**: either the independent certification is obtained
(the three lane packets are unchanged in the ledger and can be re-dispatched), or the owner accepts the
root self-audits explicitly as a substitute. This root does not make that substitution on its own
authority.

## 6. Authorized deviations from the literal plan (all recorded as root rulings)

| Ruling | Deviation | Authority basis |
| --- | --- | --- |
| R-03 | FR-10 is two-phase (FRONT verbatim Appendix-A restoration, TAIL reconciliation) rather than strictly last | contract §4 FR-10 required result ("match frozen authority") plus the reconciliation's P2 ordering |
| R-04.c | FR-07 is split into FR-07-A (source-side binding, landed) and FR-07-B (final closure after FR-15) to break the §6 cycle {FR-07, FR-15} | contract §6's own phrase "**final** FR-07 claimability closure" |
| R-07.b | FR-03's tail state fields (`extent_state`, `last_frame_extent`, `tail_measurement_ref`) are **not yet published** in `schemas/gate3/refinement.json` | additive-optional schema work reserved to FR-10's TAIL phase; runtime state is carried and enforced today |
| R-12 | A.13's representative-runtime fixture was corrected (real named bytes; pin keys derived from the produced record) with **every assertion byte-identical** | A.13's own §12F rationale requires a *representative* runtime record; FR-01 and FR-11 mandatorily refuse the previously-constructed invalid ones |
| R-13 | The byte-binding predicates were made `collections.abc`-tolerant so they work on FR-11's deep-frozen records | FR-11 mandates deep-immutable records; FR-01 mandates the predicates over those records |

## 7. `NOT_OBSERVED` (explicit)

- `RT-01`–`RT-04` **not executed** — no runtime matrix evidence exists for this SHA.
- No protected/archive media execution; no real-media editing or export; no production promotion.
- No provider/cloud inference, external model calls, model download, or model change.
- No target-Mac runtime equivalence evidence; local FFmpeg/ffprobe agreement is unmeasured.
- Real human editorial authority: **not** observed (all decisions in evidence are synthetic fixtures).
- `docs/gate3/**` runner output remains untracked generated state, not committed evidence.

## 8. Explicit non-claims

1. Static completion does **not** promote maturity; maturity remains `M1_CONTRACTED`.
2. Passing synthetic/static suites does **not** authorize `M4`, protected media, production export,
   provider use, or Gate promotion.
3. This artifact is **not** evidence of real-media frame accuracy, OTIO/Premiere round-trip precision, or
   archive-scale readiness.
4. Independent certification (§5) is **pending**; until it is recorded as acceptable, this freeze is
   provisional.
5. `FR-07-B` is **not** closed; the receipt's final claimability closure awaits FR-10's TAIL phase.

## 9. Runtime handoff

A **fresh** DeepSeek Harness validator epoch must, on the frozen selected SHA recorded in §1, execute
`docs/superpowers/plans/2026-09-14-gate3-selected-candidate-runtime-certification.md`:

1. `RT-01` source timing / local-tool agreement;
2. `RT-02` authority/adversarial attacks;
3. `RT-03` full synthetic Task-35/36 chain;
4. `RT-04` isolated durability/resource/restart campaign.

The runtime root is **read/execute/evidence only**. On any load-bearing failure it must persist the exact
failure evidence, mark the runtime group `FAILED`, **stop**, and **not patch** — awaiting a fresh
authorized repair epoch. Heavy local FFmpeg execution remains one heavy lease at a time, and `RT-04`
resource measurement runs in isolation. This root does **not** begin that epoch.
