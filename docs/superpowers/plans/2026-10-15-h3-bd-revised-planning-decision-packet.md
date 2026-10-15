# Revised B/D Planning-Only Decision Packet — Candidate v1

**Date:** 2026-10-15
**Status:** `REVISED_PROPOSAL / NOT_INDEPENDENTLY_ACCEPTED / NOT_DISPATCH_AUTHORITY`
**Depends on:** `docs/agent-runs/run-20261015-h3-bd-native-planning-pilot/outcome-and-evidence.md`
**Purpose:** replace the pilot's rejected B duplicate package with a correct evidence workstream and gate D follow-ups on actual dependency and contract evidence. No H3 source worker is authorized.

## Proposal table

| Packet ID | Type | Proposed outcome | Dependencies | Source-write authority |
| --- | --- | --- | --- | --- |
| `B-EVIDENCE-01` | Documentary reconciliation, not BUILD H3 | Resolve B05 receipt base SHA/tree inconsistency; preserve historical receipt; identify canonical B04/B05 adoption/lineage evidence; establish or explicitly mark unknown combined B05/C05 regression and C05 acceptance. | Immutable main + B04/B05 audits + accepted C05 candidate/review; any corrective authority separately required. | NONE |
| `D-P1` | Conditional reused-candidate acceptance/readiness assessment | Verify D02 candidate two-file hardening vs main; determine real residual delta only after C05 exact accepted review and frozen interface exception/shape. | `H3-C05 HARD_BUILD`, shared CLI/adapter owner, independent reviewer. | NONE; `PROPOSAL_NOT_READY` |
| `D-P2` | Conditional minimal-port planning | Reconcile D05 tested candidate independently from documentary evidence branch; isolate actual Gate-1 harness/test delta against then-current main; no cherry-pick/merge without new authority. | accepted D02/D03/D04 + contract/ancestry and resource gate. | NONE; `PROPOSAL_NOT_READY` |
| `BD-CONTRACT-01` | Shared-interface arbiter packet, not source BUILD | Freeze `UnsupportedModalityError` identity, accepted envelope/sequence form, B/D↔C05 consumed/produced contract; determine future *one* writer per touched path. | Accepted/source-native interface evidence, not branch naming. | NONE |

`B-QUERY-ENVELOPE`: **REJECTED AS DUPLICATE**; typed envelope already exists on main and the adapter rejects unsupported modalities before backend operations. Do not resurrect without a newly measured missing behavior.

## B-EVIDENCE-01 — exact acceptance questions

1. Verify `execution/ag-b05-03-candidate-reconciliation@e40cb22412ca2b7af5b9bc185b6407f2afc699b7` and receipt blob `fca2b7c1926b49451288bb49dc383995aebceb97`.
2. Preserve the historical wrong `base_tree=9b120f...`; verified `main@1ae60a9...` tree is `c7b8d...`. Publish a *successor correction proposal*, not overwrite the audit.
3. Confirm claimed B04 parity across exact accepted interface blobs `src/vip_fvs/semantic_index.py` and `src/vip_fvs/retrieval_adapter.py`; identify any remaining ancestry-based preflight policy mismatch without inventing a synthetic ancestor.
4. Read exact C05 source candidate `61cb7df19adf4f1f95fe82e55de7b336bf99cbc8`, historic acceptance candidate/review if known, and `docs/agent-runs/run-20261015-ag-c05-06/cli-integration-contract.json`.
5. Separate CURRENT SOURCE PRESENT, TESTED_CANDIDATE, REVIEWED, OWNER_ACCEPTED, CURRENT_READY; report missing acceptance and combined regression as `NOT_OBSERVED` when needed.
6. Deliver documentary matrix of resolved discrepancies, unknowns, exact responsible authority and available tests; no code writes or administrative status promotion.

## D-P1 — conditional D02

- Candidate `f85ab74ef470d559d069d84de7730ea03ca6dfb0`, tree `4924cd8ce741e71f3793076f6bc02e2af9a7de3b`, direct child of main baseline.
- Changed source `src/vip_fvs/query_modality.py` and unit test. Main already contains `QueryEnvelope`.
- Candidate defines `UnsupportedModalityError` within query_modality, while canonical retrieval_adapter currently defines it locally; either accepted identity choice requires explicit shared-contract proposal, not blind duplication.
- Verify hard C05 dependency and accepted consumed shape. Test the *exact future integrated candidate*, not just historical candidate tests. Existing 91/678 test counts are agent-reported historical results until rerun.
- No new source package unless exact uncovered behavior/contract gap is demonstrated. A proposed two-file minimal delta needs separate exact grant, owner, lease, test and independent review.

## D-P2 — conditional D05

- Historical tested candidate `8072a81ab72e2430866fd6942a79fed36114777f`, tree `d7d3d41eb7a4e57c9fee432305812ae09da863a1` (agent-reported source identity until exact fetch).
- Documentary/evidence head `2da9ae79f34494091c3ccaecc14431be3d72d4b7`, tree `f07f9046aabe4b40a71d8da0b741a422c81ae33c`.
- Compare main with candidate and branch ancestry; historical head is significantly diverged and has many unrelated paths. No whole-branch merge.
- Depend on D02,D03,D04 in the accepted operative source lineage (not a stale Atlas snapshot alone).
- Produce an exact, tested, minimal change proposal in `src/gate1/harness.py` and the identified `tests/gate1/` files only if evidence shows missing capability. Do not assume tests or Gate-1 benchmark/maturity promotion.

## BD-CONTRACT-01 — explicit cross-area arbitration

Inputs to verify:
- `main@1ae60a9...`: query_modality `7db721771a0cadfa0961ef6ce1f6386c17604878`, retrieval_adapter `0f0268d83da4ff6c06c45ad54d85070071d6e155`.
- Published D02 source candidate blob `af606462ee21c9ff4dec2c75757bfdb4f426f52f`.
- C05 published evidence `61cb7df...`, B05 canonical implementation and accepted source registry.

Questions to resolve:
- Is `UnsupportedModalityError` imported/exported from one canonical module? What do existing clients import?
- Do APIs accept exactly one `QueryEnvelope`, text string or text-string sequence? Are mixed sequences allowed or rejected? What should be fail-closed?
- Which operator owns a change to `src/vip_fvs/retrieval_adapter.py`, `src/vip_fvs/query_modality.py` and shared `src/vip_fvs/cli.py`?
- Which tests establish backward compatibility, offline zero-I/O validation and source-native temporal honesty?

**Decision gate:** freeze exact consumed/produced contract, assign one prospective exclusive writer per shared path, derive consumer regression tests. This is owner/controller/contract arbitration, not a mutation.

## Independent skeptical review and completion criteria

An independent reviewer must inspect this exact packet and companion outcome receipt, check canonical/candidate Git identity claims, ensure no duplicate B implementation, C05 accepted basis, D02 dependency and D05 candidate/evidence split, and classify findings with severity.

Possible dispositions:
- `ACCEPT_FOR_PLANNING_ONLY`: packet objectively grounds conditional work and remaining open gates (does not make any H3 READY).
- `ACCEPT_WITH_LIMITS_FOR_PLANNING`: exact limitations identified and unclosed operational claims prohibited.
- `NEEDS_REVISION`: contradiction or duplicate remains.
- `NOT_OBSERVED`: missing candidate/reviewer evidence.

No branch/worktree ownership, source grant, lease, Atlas status, source execution or main merge is conferred by accepting this planning packet.

## Rollout sequence after packet review

1. Only once this packet is accepted for planning: gather A/C/E/F/G current evidence with **fresh independent planning roots**, right-sized tasks, and no duplicate code proposals.
2. Native planning roots should use verified isolated worktrees; where impossible mark deviation rather than implying compliance. Never mutate shared dirty checkout.
3. Reconcile new proposals with BD-CONTRACT-01 and frozen F01/E04 boundaries before operational H3 scheduling.
4. Obtain explicit owner approval of executable successor contracts/task grants and any DAG/Atlas adoption separately; the planning approval is not operational authority.

**Next owner choice:** approve this correction as a documentary direction and authorize one exact-artifact skeptical planning review, or request a revision. No new source implementation, task grant or execution is inferred.
