> **CERTIFICATION ANSWERED (2026-09-15).** The fresh three-lane A/B/C re-certification this artifact's
> §6 required has now been run from `32eb36438149ed307f8044425005838bf0c2c1f3`. All three sealed lanes
> returned `BLOCKERS` and the root confirmed nine BLOCKER-class findings, so the result is
> **`STATIC_RE_CERTIFICATION_BLOCKED`**: this frozen state is **not** statically certified, no runtime
> handoff is issued, `FR-07` remains `NOT_MET`, and `FR-01`–`FR-15` is **4/15 MET**. The
> `REMEDIATION_GENERATION_1_COMPLETE — FRESH CERTIFICATION NOT_OBSERVED` status line below is
> historical; the answered outcome is recorded additively in
> `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`. Nothing below this banner has been
> altered; this freeze remains historically accurate as a description of the remediated state.

# Gate-3 Selected-Candidate — Remediation Generation 1 Freeze and Runtime Handoff

**Artifact status:** `REMEDIATION_GENERATION_1_COMPLETE — FRESH CERTIFICATION NOT_OBSERVED`
**Supersedes:** `SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md` (pre-remediation freeze at
certification target `0d539523033e780292b1f9c9258f463ab652983a` / tip `6292915`), which certification
round 1 rendered non-certifiable.
**Run ID:** `run-20260914-gate3-selected-implementation-v1`
**Maturity at freeze:** `M1_CONTRACTED` (unchanged — this artifact does **not** promote maturity)
**Maturity ceiling under current authorization:** `M3_SYNTHETIC_READY`

> **Non-claim.** This artifact records a *static* state and prepares a runtime handoff. It is **not**
> runtime certification, **not** a Gate promotion, and **not** production or real-media authority.
> `RT-01`–`RT-04` have **not** been executed. A fresh, independent three-lane re-certification from
> the SHA below has **not** been run, so **no final static closure is claimed** and `FR-07` is **not**
> asserted met. The work is bounded, verified, and left ready for that re-certification.

## 1. Identity

| Field | Value |
| --- | --- |
| Branch | `experiment/gate3-selected-candidate-v1` |
| **Frozen selected SHA** | `32eb36438149ed307f8044425005838bf0c2c1f3` |
| Substrate base (Candidate A) | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` |
| Round-1 certification target (historical) | `0d539523033e780292b1f9c9258f463ab652983a` |
| Static-check base | `f6b4df2638273bcf10140551573fd90b5110b0b9` |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — **unchanged** (`blob` gate PASS) |
| Candidate-B leakage | `src/gate3_challenger_b/**`, `tests/gate3_challenger_b/**` — **absent** |
| Changed paths vs static-check base | 110 |

## 2. Verified evidence at the frozen SHA

All commands were run from a clean worktree at `32eb364`, **serially** (the shared heavy-lease lock
makes concurrent suite runs produce spurious `lease held` failures).

| Command | Observed result |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | **exit 0** — `Ran 486 tests … OK`; 0 failures, 0 errors, **0 skipped** |
| `bash scripts/run-gate3-suite.sh` | **exit 0** — `"failures": []` |
| `python3 scripts/verify-gate3.py` | **exit 0** — `verification_verdict: PASS`, `mandatory_checks_passed: true`, 4/4 checks PASS, `agreement = AGREE` |
| `gate3_static_checks.py --check properties,scope,blob,placeholders,inventory,suite,verify` | **exit 0** — `OVERALL: PASS`, every check PASS |

Inventory: **65** test modules, **486** `def test_` methods, **486** executed — the method count and
the executed count agree exactly, so no test is uncollected.

The single skip marker in the tree (`tests/gate3/test_suite_budget.py`: *"authoritative runner not
executed in this workspace"*) **does not fire** in this run, because the runner artifact now exists.
It therefore contributes **0** skips here; earlier lane reports of `skipped=1` predate the runner
artifact and represented the same conditional, not a weakened assertion.

## 3. Remediation generations

### Generation 1, wave 1 (pre-integration lineage `e14ec17`)

| Lane | Defect closed |
| --- | --- |
| R1 | FX-1 receipt binding; FR-07 D2/D3; the vacuous FR-07 case |
| R2 | FX-3 `exact` residual arithmetic (`measured` derived, integral-scale eligibility) |
| R3 | FX-7 `schema_subset._const_match` boolean/numeric identity |
| root | FR-07 pass-count attribution hole (`SUCCESS_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE`) |

### Generation 1, wave 2 (all merged from `ec59280`)

| Lane | Defect closed |
| --- | --- |
| R4 (L-A) | **FX-2** — split into `is_structurally_eligible` (shape only, never grants binding) and authoritative `is_binding_eligible` (structural **+** FR-01 re-measurement of the byte source named in the C2 entry); `plan.py` and `evidence.may_consume_for_binding` now consume the authoritative predicate |
| R5 (L-B) | **FX-4** — technical QC can no longer PASS over evidence recording its own source-byte disagreement; plus the **producer** half of FR-07 D1(c) (verifier attempt identity is now caller/run-supplied and recorded verbatim) |
| R6 (L-C) | **FX-1 residual** — absent typed provenance fields no longer pass `None == None`; six distinct `…_ABSENT` axes, fail-closed |
| R7 (L-D) | **FX-8** — `asserts_policy_authorization` requires boolean identity at the producer seam; non-boolean values get a distinct type code |
| R8 (L-E) | **FX-6** — `real_authority_eligible` now requires a non-fixture `principal_ref` |

### Generation 1, wave 3

| Actor | Defect closed |
| --- | --- |
| root | **FX-5** — `export_eligible` required a `policy_decision_ref` that *resolves*; the prefix-heuristic fallback that authorized export from an unresolvable reference is deleted, and the fixture-prefix test is retained only as an additional guard (`root/R-15`) |
| root | The **false positive control** at `tests/gate3/test_fr11_plan_chain.py:373`, which asserted `export_eligible is True` for an unresolvable reference — i.e. it asserted the FX-5 exploit. Re-shaped under `R-15.c`, not deleted or weakened |
| R9 | RR-1…RR-7 — enforced the **consumer** half of FR-07 D1(c) in `receipt.py` and bound every honest call site |
| root | **RR-8** — the identical bind in R6's module, which R9 correctly found missing because lane R5's request list predated R6's module |

**Every one of the seven certification-round-1 exploits is remediated**, and two further defects
found by the root rather than by a certifier are closed (the FR-07 pass-count attribution hole and
the false positive control).

### Cross-lane integration defect (found by the root, not by either lane)

Merging R4 (FX-2) with R8 (FX-6) produced three failures in
`tests/gate3/test_fx06_principal_authority.py`. R8 authored its construction-level tests against the
pre-FX-2 substrate, where a **declaration-only** C2 entry passed the plan pin check, so a REAL plan
reached the real-authority consumption. Once R4 made the pin authoritative, the declaration-only
fixture was refused *before* the principal check, so one test failed on the expected message and two
positive controls errored. Repaired by building that fixture from real named synthetic bytes (exactly
as the FR-11 and FX-2 fixtures are); **every assertion is byte-identical**. This is the class of
defect that only whole-frontier integration can expose.

## 4. FR board — honest status

`FR-01`–`FR-15` each have their certification-round-1-named defect remediated at the frozen SHA.

**`FR-07` is nevertheless NOT claimed met.** It was the single `NOT_MET` finding of round 1. Its
named defects (D1(c) producer + consumer, D2, D3, the vacuous case, and the pass-count attribution
hole) are now all closed, but closing a defect is not the same as independent re-certification, and
this run has consistently refused to self-certify. FR closure is therefore reported as
**14/15 with FR-07 remediated-but-unre-certified**, not 15/15.

## 5. Preserved historical evidence

Certification round 1 is preserved byte-exact under
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/` (three
certifier memos, lane-B probes 1–6, README with sources and sha256 digests), committed at
`ae91bad`. Its verdict stands as recorded: **FAILED/BLOCKED** — certifier A `BLOCKERS` (FR-07
`NOT_MET`, 2 blockers), certifier B `BLOCKERS` (7 reproduced exploits), certifier C `ACCEPTABLE`.
Union without voting is why round 1 could not certify.

## 6. Required next step (not performed here)

A **fresh three-lane A/B/C re-certification from `32eb364`**, with the certifiers not reading each
other's reports and round 1 used only as historical evidence. Only its result may convert FR-07 to
met and permit a final static-closure claim.

## 7. Non-authorizations respected

No protected/archive media, no real-media edit or export, no production promotion, no
provider/cloud/model inference or download, no destructive Git operation, no write to canonical
`main`, no Gate promotion, no `T1`–`T11` redesign, no change to the five canonical evidence classes.
`RT-01`–`RT-04` were **not** executed in Root Epoch 1. Maturity remains `M1_CONTRACTED`.
