# Gate-3 Selected-Candidate — Static Re-Certification 1 Outcome

**Artifact status:** `STATIC_RE_CERTIFICATION_BLOCKED — RUNTIME HANDOFF NOT ISSUED`
**Supersedes:** nothing. This is a new post-remediation certification outcome. It does **not**
overwrite `SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md`; it supersedes that
artifact's *open certification question* and its `FRESH CERTIFICATION NOT_OBSERVED` marker, which is
now answered.
**Run ID:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `static-recertification-1`
**Epoch:** Root Epoch 1, static-certification continuation (fresh DeepSeek Harness instance)
**Maturity at outcome:** `M1_CONTRACTED` (unchanged — this artifact does **not** promote maturity)
**Maturity ceiling under current authorization:** `M3_SYNTHETIC_READY`

> **Non-claim.** This artifact records a *static* outcome. It is **not** runtime certification, **not**
> a Gate promotion, and **not** production or real-media authority. `RT-01`–`RT-04` have **not** been
> executed and are **not** authorized by this outcome. No production code, test, schema or script was
> modified during this certification continuation.

## 1. Identity

| Field | Value |
| --- | --- |
| Branch | `experiment/gate3-selected-candidate-v1` |
| **CERTIFICATION_SHA** (the exact tree all three certifiers started from) | `32eb36438149ed307f8044425005838bf0c2c1f3` |
| **PRODUCTION_CODE_SHA** | `32eb36438149ed307f8044425005838bf0c2c1f3` |
| Documentation / freeze tip at dispatch | `f7f809ddf243f7fd1a0538848acd74b5b5bf3e8f` |
| Certification-evidence integration tip | `eb3176f27eccf6dd593fea56d8a91e7160fa6b15` (documentation-only) |
| Substrate base (Candidate A) | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` |
| Static-check base | `f6b4df2638273bcf10140551573fd90b5110b0b9` (110 changed paths) |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) |
| Candidate-B namespace | absent |

The certified production code and the documentation tip differ **only** in documentation:
`git diff --name-only 32eb364..f7f809d -- . ':(exclude)docs/'` is empty, and the `src`, `tests`,
`schemas` and `scripts` subtree objects are byte-identical between the two refs. The current
non-superseded freeze artifact names `32eb364…` as the frozen selected SHA and as the
re-certification subject, so `CERTIFICATION_SHA == PRODUCTION_CODE_SHA`.

## 2. Outcome

Three fresh, independent, sealed certifier lanes were dispatched simultaneously from exactly
`32eb364…`, each in its own new worktree and branch, each with a distinct question, none permitted to
read the round-1 certifier memos or a sibling lane before handing off.

| Lane | Question | Verdict |
| --- | --- | --- |
| RC1-A | authority / spec compliance, `FR-01`–`FR-15`, `T1`–`T11`, evidence-class discipline, synthetic-vs-real boundary | `BLOCKERS` |
| RC1-B | adversarial false-green / authority attack | `BLOCKERS` (12 reproduced exploits, 7 attacks correctly rejected) |
| RC1-C | integration / completeness / regression | `BLOCKERS` |

**All three sealed lanes returned `BLOCKERS`.** The root reproduced every blocker in its own
worktrees rather than deciding by vote, and did not dismiss any finding as speculative. Nine
deduplicated, root-confirmed BLOCKER-class findings defeat static certification:

| # | FR | Blocker |
| --- | --- | --- |
| BLOCKER-1 | FR-01 | The "verified persisted measurement artifact" branch (`container.py:141-183`) never resolves the declared digest to any bytes, so a caller-authored artifact grants binding authority. |
| BLOCKER-2 | FR-02 / T8 | The authoritative binding predicate trusts the record's own `dts_evidence_required` flag instead of re-deriving it from the measured bytes (`refinement.py:158-164`, `:259-260`). |
| BLOCKER-3 | FR-02 / T2 | `source_frame` endpoints are never bounded to the retained presentation enumeration in the authoritative predicate (`refinement.py:153-155`); `refine()` does enforce it. |
| BLOCKER-4 | FR-06 / FR-14 | Technical QC can PASS over support evidence that is not bound to the attestation's bytes; `refinement_id` is not content-addressed, so records over different byte sources collide (`evidence.py:55-56`, `qc.py:79-83`, `refinement.py:317,334`). |
| BLOCKER-5 | FR-07 | Suite pass-count attribution is circular: the manifest's own `tests_passed` is adopted with no `tests_passed <= modules_executed` check (`receipt.py:98-128`). |
| BLOCKER-6 | FR-07 / FR-08 | The receipt never re-verifies the persisted manifest's load-bearing digest inventory (`receipt.py:139-151`; `reconcile_output_artifact_digests` never called). |
| BLOCKER-7 | FR-07 | Candidate and attempt identity are not bound to the manifest's identity fields: `receipt.py:149` admits `idempotency_key`/`attempt_id` as candidate-SHA spellings, and the manifest `attempt_id` is never compared with `expected_verifier_attempt_id`. |
| BLOCKER-8 | FR-03 / FR-10 | `schemas/gate3/refinement.json` is `additionalProperties: false` and omits `extent_state`, `last_frame_extent`, `tail_measurement_ref`, which `refinement.py:371-374` emits for every stream-tail interval. Recorded as deferred residual `R-07.b`; FR-10's TAIL phase never published it. |
| BLOCKER-9 | FR-12 | `relations.py:26-44` accepts a mapping whose `computed_exactness` is `unverified` (and even an unrelated-hop mapping) as licensing a cross-space `DUPLICATE` relation, breaking the contract §6 FR-04 → FR-12 ordering. |

Four further MAJOR-class findings and four MINOR-class observations are recorded in the root
adjudication; they are not independent blockers but are part of the picture a future remediation epoch
needs.

## 3. FR board — honest status

The prior controller's "FR-01–FR-15 = 14/15 with FR-07 remediated-but-un-re-certified" **cannot be
sustained**. It depended on certification not having been attempted. Fresh certification has now
substantiated live authority defects in FRs that were reported remediated.

**Final static closure count: `FR-01`–`FR-15 = 4/15 MET`** — `FR-04`, `FR-05`, `FR-08`, `FR-13`. Nine
FRs carry a BLOCKER-class finding (`FR-01`, `FR-02`, `FR-03`, `FR-06`, `FR-07`, `FR-10`, `FR-12`,
`FR-14`, `FR-15`) and two carry MAJOR-class findings only (`FR-09`, `FR-11`).

**`FR-07` final state: `NOT_MET`** — not promoted, and no longer merely "un-re-certified": three
independent root-confirmed blockers (BLOCKER-5, BLOCKER-6, BLOCKER-7) sit on the claimability seam, and
the candidate/attempt identity overload was reproduced through the shipped
`scripts/make-gate3-receipt.py` entry point using the manifest the authoritative runner itself
persisted.

## 4. Static evidence that was green

Green evidence does not offset the blockers, but is recorded so the state is not misread as broken:

- `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → exit 0, `Ran 486 tests
  … OK`, 0 failures, 0 errors (65 modules, 486 `def test_` methods, independently enumerated).
- `bash scripts/run-gate3-suite.sh` → exit 0, `modules_executed = 65/65`, `failures = []`,
  `candidate_revision = 32eb364…`.
- `python3 scripts/verify-gate3.py` → exit 0, `verification_verdict PASS`,
  `mandatory_checks_passed true`, 4/4 checks PASS, `agreement AGREE`.
- `gate3_static_checks.py` (`placeholders,scope,blob,schemas,properties,inventory,suite,verify`) →
  `OVERALL: PASS`, `changed_paths = 110` at `32eb364` and `158` at the post-integration tip with all
  certifier evidence in scope.
- Canonical contract blob unchanged; Candidate-B namespace absent; repeated runs deterministic with
  distinct attempt identities.

The frozen suite is green **and** nine authority blockers are live. That is the finding: the blockers
are not caught by the current test surface.

## 5. Disposition and required next step (not performed here)

`STATIC_CERTIFICATION` is `FAILED/BLOCKED`. Static-certification gate condition 3 of the execution
contract §10 ("three independent frozen-SHA certification surfaces acceptable") fails, so the
conditional runtime authorization in `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §4 is **not**
triggered.

This continuation controller is certification-only. **No remediation was performed**, no production
fix was written, and remediation generation 2 was **not** entered. The decision to open a further
bounded remediation generation, and its scope, belongs to the controller/owner after this result. The
blocker union in §2 is the exact work list.

## 6. Preserved historical evidence and non-claims

- Certification round 1 remains byte-exact at `certification-round-1/` and was not overwritten.
- `RT-01`–`RT-04` **NOT executed**; no runtime matrix, no protected/archive media, no real-media edit
  or export, no provider/cloud/model inference or download, no model change, no target-Mac runtime
  measurement.
- No Gate promotion; maturity remains `M1_CONTRACTED`; ceiling `M3_SYNTHETIC_READY`.
- No `T1`–`T11` redesign; the five canonical evidence classes are unchanged; `NOT_OBSERVED` remains a
  status marker, not an evidence class.
- `docs/gate3/**` runner output remains untracked generated state, deliberately not committed.
- Unresolved `NOT_OBSERVED`: runtime behaviour of any kind; real/protected-media editing, QC or export;
  production renderer selection; real human editorial authority; target-Mac equivalence; provider or
  cloud behaviour; FFmpeg/ffprobe agreement.

## 7. Evidence pointers

- Root adjudication (blocker union, adjudication, FR board):
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md`
- Root verification transcript:
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_VERIFICATION_EVIDENCE.md`
- Sealed certifier memos and lane evidence:
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/memos/**`,
  `lane-A/**`, `lane-B/**`, `lane-C/**`
- Ledger: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md` section 25
