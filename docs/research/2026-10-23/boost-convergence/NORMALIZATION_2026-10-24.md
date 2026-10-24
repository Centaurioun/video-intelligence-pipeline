# Normalization Record — Root-H Boost-Convergence Documentation Set

**Date:** 2026-10-24  
**Status:** HISTORICAL DOCUMENTATION NORMALIZATION RECORD — not an approval, grant, certification, or merge authorization.  
**Normalized set:** the 17 documents imported byte-identically from PR #129 head `c9702b065d75191a8c779e1a05e4152153c7a61a` into this branch, then annotated per the governing review.  
**Governing review:** R2 FINAL_REPORT, GOAL_ID `VIP-PRC-20261024-R2`, report commit `17d14342e63d29303095f89e811d927ec1ee845e` (findings F1–F12, document adoption matrix §11, Owner decisions §13).

## 1. What this document is for

PR #129 must not be merged as-is: its documents contain stale identities, unmarked supersession, invalid test selectors, and an under-specified administrative surface. This record makes the set reviewable as dated evidence without rewriting the history it records. It maps each imported document to its disposition, records the generation / candidate / trust chronology, lists the bounded repairs applied and where, and lists the Owner-reserved decisions that remain open.

**Import verification:** all 17 files in the import commit are byte-identical to `c9702b06` (verified with `git diff c9702b06 -- <17 paths>` producing empty output). Normalization notes are appended in later commits; the Owner-quoted approval text is never altered. `EVIDENCE_AND_DECISIONS.md`, `IMPLEMENTATION_SEQUENCE.md`, and `CODEX_GOAL.md` are preserved without any edit.

## 2. What this document is NOT

- Not an Owner approval, re-confirmation, or attestation of any quoted Owner reply.
- Not an implementation grant; the only exact-path grants that exist are separate administrative trust-tree records, and this document activates none of them.
- Not an accepted-dependency decision; `accepted_mutation_bases` remains `[]` and no `ACCEPTED_AS_MUTATION_BASE` record exists.
- Not production Owner trust; no real Owner key, signed decision, or provisioned trust root was observed.
- Not an architecture decision, canonical guidance, or `docs/INDEX.md` registration (index registration is Owner-reserved and was not performed).
- Not a merge, review, certification, Gate-promotion, or PR-acceptance authorization for PR #129, #130, #131, or #132.
- Not a verification of test execution; no candidate test suite was run during normalization.

## 3. Generation map (design lineage)

| Generation | Design identity | Approval | Plan | Code candidate |
|---|---|---|---|---|
| G1 / v1 mutation admission | `ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md` | `OWNER_ROOT_H_DESIGN_APPROVAL.md` (`OWNER_APPROVED_FOR_IMPLEMENTATION_PLANNING`) | `docs/superpowers/plans/2026-10-23-root-h-mutation-admission-implementation-plan.md` | PR #130 `a7f7236` |
| G2 / v2 typed mutation base | `ROOT_H_V2_MUTATION_BASE_SUCCESSOR_DESIGN_PROPOSAL.md` | `OWNER_ROOT_H_V2_DESIGN_APPROVAL.md` (`OWNER_APPROVED_DESIGN / READY_FOR_IMPLEMENTATION_PLANNING`) | `docs/superpowers/plans/2026-10-23-root-h-mutation-base-v2-successor-implementation-plan.md` | PR #131 `9715d57` |
| G3 / Owner Witness hybrid | `docs/superpowers/specs/2026-10-23-root-h-owner-decision-witness-hybrid-design.md` | `OWNER_ROOT_H_WITNESS_HYBRID_DESIGN_APPROVAL.md` (`OWNER_APPROVED_ARCHITECTURE / READY_FOR_IMPLEMENTATION_PLAN_REVIEW`) | `docs/superpowers/plans/2026-10-23-root-h-owner-decision-witness-implementation-plan.md` | PR #132 `0edb12a` |
| G4 / CP3 certification protocol (operational, not a design) | `ROOT_H_CP3_CERTIFICATION_AND_ROLLOUT.md` | none (review-ready instructions) | — | certifies `c3ad024` |

The designs are additive in intent (G2 adds a typed discriminator; G3 adds a trust layer). The **code candidates are not additive in Git ancestry** — see §4.

## 4. Code lineage and certification non-transfer (F4)

- PR #130 `a7f7236705835a0477cc03c355ba5f839c23be57`, PR #131 `9715d57fc898ef5ad35c17d2f14e99904c5b8be4`, and PR #132 `0edb12adac3fdeabc67bcba53112287ee4542b5c` are **sibling branches from `17edacbe64983ae284f09a8386377200bf538ec3`**.
- PR #131's merge-base with main is `17edacbe`; it is not a descendant of PR #130.
- PR #132's merge-base with main is `17edacbe` and its parent is `eea662d`, not PR #131; it copies/replaces verifier portions rather than composing on #131.
- CP3's certification of `c3ad024` therefore does **not** transfer to #131 or #132. A green suite on one candidate is not evidence that another candidate's behavior is preserved by lineage.
- The v2 plan and the witness plan were repaired to name PR #131 explicitly and to stop describing the candidates as an extending/stacked chain.

## 5. Trust identity chronology (F3)

Observed administrative bootstrap chain: `27dc1d18 → 68d72be → ae048af → 621385b4` on branch `execution/execution-portfolio-20260924-v1/bootstrap` (not on `main`).

- `27dc1d18252e3c38f2fe0b232f4095ea49d05695` — stale local bootstrap cited by the CP3 baseline as previously observed.
- `68d72be4375608952c3a4e0da16ab27a73053b2c` — CP3's fixed-trust target; contains only the v1 mutation task-packet schema.
- `ae048af1898aadd30088eaf984d665b40cb8614b` — witness-approval observed bootstrap; contains the six v2-generation schemas.
- `621385b48d55e3dde9e5d823d7fdb07afffdd8c1` — live tip observed 2026-10-24; contains the v2 trust index and witness registry.

Because CP3 targets `68d72be` (an ancestor of the live tip) and certifies `c3ad024` (two commits behind PR #130 head `a7f7236`), CP3 is a point-in-time protocol that requires re-freeze against the current candidate and trust tip before use. The original CP3 instructions were left intact; a dated note was appended.

## 6. Exact-path grants and accepted-dependency status (F2)

The approvals deny that they themselves grant implementation authority. That denial must not be generalized into "no implementation grant exists." Separate prospective, exact-path, branch/base/writer/date-bound records exist in the administrative trust tree (not in PR #129):

| Trust slot | Generation | Exact write paths | Recorded |
|---|---|---|---|
| `root-h-mutation-admission-20261023` | G1 | `scripts/verify-workspace.sh`; `tests/scripts/test_verify_workspace_source_authorization.py` | 2026-10-23 |
| `root-h-mutation-base-v2-authorized-20261023` | G2 | same two paths + 11 exact administrative/schema paths | 2026-10-23 |
| `root-h-owner-witness-synthetic-20261023-v1` | G3 | four paths; **synthetic only** (`synthetic_only: true`), recorded 2026-10-24 | 2026-10-24 |

All three are `PROSPECTIVE_EXACT_*` grants with `CANONICAL_MAIN_INTEGRATION_AUTHORIZED: false`, `GATE_PROMOTION_AUTHORIZED: false`, `WILDCARD_SOURCE_GRANTS_AUTHORIZED: false`, `FORCE_PUSH_AUTHORIZED: false`. They do not authorize a different writer, branch, base, additional path, dependency acceptance, or this documentation work. **No accepted-dependency decision and no production Owner trust exist** (`accepted_mutation_bases: []`, witness registry `records: []`, `no_real_dependency_acceptance_issued: true`).

## 7. Owner attribution gap (F1)

The only record of the Owner's replies is a quoted line inside documents committed under the Owner's shared Git identity. The commit chain is unsigned, and there are zero GitHub review attestations or Owner-authored review comments for these planning commits. Independent first-party attestation is **NOT_OBSERVED**. This is a verifiability gap; it is not evidence that the quoted replies are false. The three approval files were annotated with a dated normalization note stating this; the quoted Owner text is unchanged.

## 8. Supersession and precedence (F7)

- The v2 design proposal's original status (`NOT OWNER APPROVED`, closing `PENDING OWNER RATIFICATION`) reflects its 2026-10-23 pre-ratification state. It was subsequently ratified by `OWNER_ROOT_H_V2_DESIGN_APPROVAL.md` at design commit `c81a4e20b7bb72c7c4651337760446d9eaafc358`, blob `d77c263301edff43acd13f3336eab02a65103154`. The original lines are preserved; a dated note records the ratification.
- Precedence for design intent: v1 approval → v2 approval (additive) → witness approval (additive trust layer). CP3 remains a point-in-time certification protocol, superseded as current state by the trust chronology in §5 but preserved as historical instructions.
- Handoffs `CODEX_ROOT_H_NEXT_GOAL.md`, `CODEX_ROOT_H_V2_NEXT_GOAL.md`, `CODEX_ROOT_H_OWNER_WITNESS_NEXT_GOAL.md`, `CODEX_ROOT_H_CERTIFICATION_GOAL.md` are marked at the top as superseded by this normalized handoff. Their original content is untouched.

## 9. Administrative surface (F5)

The v2-generation administrative surface is already published in the trust tree (present at `ae048af`, `621385b4`; **absent at `68d72be`**): six new closed schemas under `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/schemas/` — `root-h-mutation-task-packet.v2.schema.json`, `root-h-mutation-base-observation.v1.schema.json`, `root-h-accepted-mutation-base.v1.schema.json`, `root-h-accepted-mutation-base.v2.schema.json`, `root-h-owner-decision-witness.v1.schema.json`, `root-h-owner-decision-witness-registry.v1.schema.json` — plus the published witness registry path/schema (`root-h-owner-decision-witness-registry-20261023-v1.json`), and the `root-h-mutation-base-v2-trust-index.v1` block in `manifest.json` (observations, `accepted_mutation_bases: []`). The v2 plan was repaired to verify/adopt this published surface instead of instructing Admin to "create" it. The witness plan was repaired to add explicit Consumer Intent / signed decision / checkpoint schema and registry tasks in a separate serialized admin lane, without assuming writable trust paths.

## 10. Test selectors and counts (F6)

Corrected selectors were verified statically against the referenced candidate test names (no pytest run):

| Document | Original selector | Resolution at PR #130 head `a7f7236` | Corrected selector |
|---|---|---|---|
| v1 plan line 71 | `-k mutation_historical` | **0** test node names | `-k 'mutation_gate or mutation_packet'` (6 + 3) |
| v1 plan line 85 | `-k mutation_base` | **0** test node names | `-k mutation_gate` (6) |
| v1 plan line 107 | `-k mutation_inventory` | 3 | unchanged |
| witness plan line 66 | `-k 'intent or jcs or duplicate'` | resolves in `test_root_h_owner_witness.py` (3/3/1) | unchanged |
| witness plan line 79 | `-k 'checkpoint or anchor or rotation'` | resolves (2/2/0; `rotation` absent but selector still collects) | unchanged |
| witness plan line 92 | `-k 'owner_signature or owner_ref or decision_replay or tampered_tree or revoked'` | resolves (1 each) | unchanged |
| witness plan line 105 | `-k 'v2_real_dependency or v2_signed_dependency'` | resolves in `test_verify_workspace_source_authorization.py` at PR #132 (1 each) | unchanged |

Static function counts observed: 125 `def test_*` functions in the verifier test file at `a7f7236` (6 `mutation_gate`, 3 `mutation_packet`, 3 `mutation_inventory`); 155 at `9715d57`; 147 in the verifier test file at `0edb12a` plus 22 unittest methods in its witness test file. Historical documents report 141 (v1/witness plans) and 122 (CP3). These are **reported** counts; no collection or execution count was observed.

## 11. Rejected-alternatives gap (F11)

The erratum describes a "report-only" mutation-reporting option as insufficient because it does not deny mutation, then later evidence and plans do not restate why it was finally dropped. This record preserves the rejected alternative and its stated reason:

- **Alternative:** report-only mutation reporting (no denial).
- **Where rejected:** `ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md` (`:16`), with the erratum further presenting a combined option in the evidence document.
- **Stated reason:** insufficient — it does not deny mutation, so it cannot enforce the current-write predicate.
- **Reconsideration trigger (from R2):** only if a later design introduces a separate enforcement plane with equivalent deny semantics.
- **Gap:** the later plans do not explicitly restate the final disposition; no new decision is made here.

## 12. Document disposition summary (R2 §11; candidate evidence R2 §8)

| Document | Disposition | Action taken |
|---|---|---|
| `OWNER_ROOT_H_DESIGN_APPROVAL.md` | `ADOPT_AS_DATED_AUTHORITY_EVIDENCE` | appended attribution/grant note |
| `OWNER_ROOT_H_V2_DESIGN_APPROVAL.md` | `ADOPT_AS_DATED_AUTHORITY_EVIDENCE` | appended attribution/grant note |
| `OWNER_ROOT_H_WITNESS_HYBRID_DESIGN_APPROVAL.md` | `ADOPT_AS_DATED_AUTHORITY_EVIDENCE` | appended attribution/grant/trust note |
| `EVIDENCE_AND_DECISIONS.md` | `PRESERVE_AS_HISTORICAL_EVIDENCE` | untouched |
| `IMPLEMENTATION_SEQUENCE.md` | `PRESERVE_AS_PROPOSAL` | untouched |
| `ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md` | `ADOPT_AS_DESIGN_RATIONALE` | untouched (F11 recorded here) |
| `ROOT_H_V2_MUTATION_BASE_SUCCESSOR_DESIGN_PROPOSAL.md` | `ADOPT_WITH_BOUNDED_REPAIR` | appended supersession/lineage/trust note |
| `ROOT_H_CP3_CERTIFICATION_AND_ROLLOUT.md` | `REPAIR_REQUIRED_BEFORE_USE` | appended point-in-time note; instructions intact |
| `2026-10-23-root-h-owner-decision-witness-hybrid-design.md` | `ADOPT_AS_DURABLE_GUIDANCE` | untouched |
| `2026-10-23-root-h-mutation-admission-implementation-plan.md` | `ADOPT_FOR_PLANNING_WITH_BOUNDED_REPAIR` | corrected selectors, counts, grant note |
| `2026-10-23-root-h-mutation-base-v2-successor-implementation-plan.md` | `REPAIR_REQUIRED_BEFORE_USE` | lineage, admin-surface, schema-publication repairs |
| `2026-10-23-root-h-owner-decision-witness-implementation-plan.md` | `REPAIR_REQUIRED_BEFORE_USE` | lineage, admin-lane schema/registry tasks, count annotation |
| `CODEX_GOAL.md` | `PRESERVE_AS_HISTORICAL_EVIDENCE` | untouched |
| `CODEX_ROOT_H_NEXT_GOAL.md` | `SUPERSEDE_BY_NORMALIZED_HANDOFF` | dated top note |
| `CODEX_ROOT_H_V2_NEXT_GOAL.md` | `SUPERSEDE_BY_NORMALIZED_HANDOFF` | dated top note |
| `CODEX_ROOT_H_OWNER_WITNESS_NEXT_GOAL.md` | `SUPERSEDE_BY_NORMALIZED_HANDOFF` | dated top note |
| `CODEX_ROOT_H_CERTIFICATION_GOAL.md` | `SUPERSEDE_BY_NORMALIZED_HANDOFF` | dated top note |

PR #129 overall remains `DO_NOT_MERGE_AS_IS`; this branch supersedes it only as a normalized documentation record, not as canonical guidance.

## 13. Owner-reserved decisions that remain open (R2 §13)

1. First-party re-confirmation of the v1/v2/witness design approvals, or an explicit policy accepting agent-transcribed receipts for this trust boundary.
2. Which commit is the current fixed trust ref — `621385b4`, `ae048af`, or `68d72be`.
3. Whether G2/G3 are replacements or parallel additive candidates, and which exact tree is the integration base.
4. Whether the existing prospective grants are activated, and by which writer/branch.
5. CP3 re-freeze authority for candidate `a7f7236` against the current trust tip.
6. Real trust activation: provision the Owner Ed25519 key and signed checkpoint, or keep real dependency acceptance disabled.
7. Canonical publication of normalized architecture guidance and `docs/INDEX.md` registration; whether PR #129 is preserved as history or superseded.
8. Explicit merge authorization for any canonical-main integration.

## 14. Limits and NOT_OBSERVED

- `NOT_OBSERVED`: first-party Owner attestation; GitHub review attestations; real Owner key/checkpoint/acceptance; pytest collection or execution counts; candidate test runs; remote PR-state re-query during normalization.
- `NOT_OBSERVED`: `docs/INDEX.md` registration (deliberately not performed; Owner-reserved).
- Link and SHAs were checked statically in the local repository; external URL liveness was not re-verified.
- This record makes no claim about the correctness or production suitability of the Root-H design.
