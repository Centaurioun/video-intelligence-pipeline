# A-7 P2 Governance Reconciliation — Conditional Owner Decision

**Status:** Draft for contract-owner review. This record reconciles the Owner's conditional P2 direction with current repository authority. It does not claim contract-owner concurrence, implement A-7, authorize real-media execution, or promote a Gate.

**Canonical base:** `f59657db3a52b09f3988b8144c11bc1a0ada4854` (2026-10-28). The draft was prepared on an isolated branch from this exact commit.

**Owner direction:** The Repository Owner approved the §3 P2 verified positional track-ID rule in `docs/decisions/2026-10-25-g3-a7-cross-contract-integration-readiness.md`, conditional on documented concurrence from the responsible contract owners. That condition is preserved verbatim in effect. The Owner separately approved the bounded source/file scope enumerated below, also conditional on applicable contract-owner dispositions.

## Decision requested from contract owners

Adopt or reject, for A-7 only, the existing readiness packet §3 rule: for an unfragmented ISO-BMFF source with `N >= 2` direct `moov/trak` children and `N` FFprobe streams, establish correspondence only when every `streams[i].id` is canonical valid lowercase `0x` hexadecimal equal to the structurally valid `tkhd.track_ID` of `traks[i]`, all IDs are usable and unique, and the selected position is in range and is video on both sides. Re-derive the relation from digest-bound source bytes and the digest-verified persisted probe artifact under the packet's `PRODUCER_SEALED` source/probe pairing label. Refuse on any missing, malformed, mismatched, ambiguous, or unsupported fact. Ordinal equality, stream-count equality, handler heuristics, and box-order plausibility alone never prove identity.

The rule adds no timing authority. Source-native PTS/timebase evidence remains the only basis for source temporal bounds; VFR endpoints must not be derived from seconds times nominal FPS. Existing A-9 origin-zero edit-list behavior remains unchanged. No schema, sealed-evidence field, receipt field, probe argv, refusal namespace, verifier, local-preview behavior, or production trust state changes are proposed.

## Authority and role-identity findings

The current repository identifies accountable roles but does not bind them to named people or record a delegation appointing the Repository Owner to each role:

- The A-7 readiness packet §6 assigns P-1 to “Owner + A-7 contract owner”; P-2 to “Owner + Gate-3 contract owner”; P-3 to “Owner + Gate-3 fixture owner”; P-4 to “Contract owner”; P-5 to “A-7/A-11 contract owner”; P-7 to “A-5 contract owner”; P-8 to “Gate-3 contract owner”; P-11 to “A-12/IT-6 contract owner”; P-12 to “A-1 contract owner”. These are role labels, not identity or delegation records.
- `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md` assigns decisions to Owner/contract-owner roles and records A-7 as pending. It does not name an A-7, Gate-3, fixture, A-12, A-1, or Root-G contract-owner delegate.
- `AGENTS.md`, `src/gate3/AGENTS.md`, `docs/architecture/CANONICAL_CONTRACTS.md`, and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` state repository and technical boundaries but do not appoint those contract owners.
- No repository `CODEOWNERS` file or current delegation record assigning these roles was found in the canonical tree.
- The Owner's current direction is direct evidence of the Owner decision only. It is not evidence that the Owner is also the separately named contract owner for any role. No concurrence is inferred from authorship of prior packets or this draft.

### ADR-0003 reconciliation

ADR-0003 removes ordinary development branch/path source-authorization enforcement and prohibits replacement administrative grants, witnesses, or equivalent blockers. It means this work must not be blocked on a fabricated branch/path grant. It does not adopt the A-7 mapping rule, assign contract-owner identity, waive the Owner's explicit concurrence condition, or remove technical evidence, parser-boundary, schema, or source-immutability protections. A-7 remains pending until the decision condition is satisfied and recorded.

## Consolidated prerequisite dispositions

| ID | Accountable authority in existing records | Evidence at canonical base | Disposition | Exact scope / boundary |
|---|---|---|---|---|
| P-1 | Repository Owner + A-7 contract owner | Owner direction in this Goal; readiness packet §6; authority matrix A-7 `(c) PENDING`; no role appointment/delegation found | **Owner decision: APPROVED conditionally. A-7 contract-owner concurrence: PENDING.** | Adopt/reject the P2 text above only. No A-7 adoption claim until concurrence is recorded. |
| P-2 / B-9 | Repository Owner + Gate-3 contract owner | Owner authorized exactly one new pure module; readiness packet §6; `src/gate3/AGENTS.md` freezes existing T1–T11 but does not authorize a new module | **Owner scope: APPROVED conditionally. Gate-3 concurrence: PENDING.** | Add only `src/gate3/stream_identity.py` for structural `tkhd.track_ID` validation and cross-namespace predicate. No edits to `container.py`, timing code, schemas, or unrelated Gate-3 modules. |
| P-3 / B-7 | Repository Owner + Gate-3 fixture owner | Owner authorized the plan's correction and exactly two digest re-baselines; readiness packet C-10 and plan S1 name the stop guards | **Owner scope: APPROVED conditionally. Fixture-owner concurrence: PENDING.** | `src/gate3/fixturegen.py` plus only the two fixture digest constants named in readiness packet C-10 / plan S1. Stop if any additional byte pin changes or any other fixture delta is required. |
| P-4 / B-3 | Repository Owner + A-7 contract owner | Owner requires re-derivation; readiness packet §3 and §6 propose no stored proof; no schema delta is approved | **Owner scope: APPROVED conditionally. Contract-owner concurrence: PENDING.** | Re-derive only. No sealed evidence, schemas, persisted record formats, receipts, or plan fields may change. |
| P-5 / B-5 | Repository Owner + A-7/A-11 contract owner | Owner bounded enforcement to bind and ReviewBundle; readiness packet §5 and §6 specify verifier/local-preview untouched | **Owner scope: APPROVED conditionally. Contract-owner concurrence: PENDING.** | Bind-time adapter and ReviewBundle validation only. No shared verifier or `local_preview.py` changes. |
| P-7 / B-4 | Repository Owner + A-5 contract owner | Owner prohibits a new stable error-code namespace; readiness packet §6 proposes reuse of existing refusal faces | **Owner scope: APPROVED conditionally. A-5 contract-owner concurrence: PENDING.** | Reuse existing refusal interfaces; tests may assert stable constants/behavior but must not create a new public refusal namespace or pin diagnostic prose as contract. |
| P-8 | Gate-3 contract owner; Repository Owner may approve governance text changes | `src/gate3/AGENTS.md` requires absent `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` and a Candidate B disposition map. Current `CANONICAL_CONTRACTS.md`, `GATE_0_EXPERIMENT_CONTRACT.md`, and root `AGENTS.md` preserve general evidence/PTS/scope controls, but no Candidate B map or equivalent selected-candidate execution contract was found. | **CONTRACT CONTENT: NOT FOUND. This draft proposes a fail-closed pre-read amendment; Gate-3 contract-owner acceptance: PENDING.** | Proposed AGENTS-only wording change: require root AGENTS + current Owner-approved task scope/authority and applicable governing contract; explicitly state the absent document and prohibit inference; retain a stop if task-specific missing directives are needed. This is task direction, not a branch/path grant or Owner Witness; ADR-0003 requires neither for ordinary development. Replace the Candidate B map sentence with a stop rule. No missing contract contents are invented or restored. |
| P-9 | Implementing Lead | `git fetch --prune origin`; `refs/heads/main` and `origin/main` both `f59657db3a52b09f3988b8144c11bc1a0ada4854`; relevant decision, plan, WBS, matrix, ADR-0003, root/child AGENTS, and architecture contracts reconciled against this base | **SATISFIED for this draft only. Reconfirm at implementation dispatch.** | Reconfirm exact source anchors and base before implementation; no authority is transferred by this check. |
| P-11 | A-12/IT-6 contract owner | Existing A-12 authority covers digest/verbatim re-verification and half-open endpoint safety; readiness packet W2C-4 and §6 specifically leave metadata-only `tkhd` scan interpretation to a contract-owner decision | **PENDING.** | Confirm the bundle's metadata-only box-header/`tkhd` enumeration is not a prohibited second full timing parse. If declined, omit S5 and document its remaining ReviewBundle validation gap. |
| P-12 | A-1 / Root-G contract owner | Readiness packet §5/§6 describes the adapter call path and identifies the parser-boundary question; no current disposition found | **PENDING.** | Confirm the adapter invocation reached through `prepare_real_source` is within the existing parser boundary. If not, stop S4 and re-scope only with new authority. |

## Proposed minimum AGENTS.md correction

This draft proposes changing only the stale pre-read reference and its dependent Candidate B sentence in `src/gate3/AGENTS.md`. The exact patch appears in this PR. “Task authorization and scope” means the user/Owner task direction, not the branch/path administrative grant or Owner Witness explicitly removed for ordinary development by ADR-0003. The patch does not introduce a replacement grant gate. It does not delete any technical safety rule: T1–T11 freeze, source-native PTS/VFR, provenance, immutability, synthetic/local scope, TDD, and task ownership remain intact. It does not claim that the missing Candidate B map has been recovered. The amendment is not effective unless accepted through the repository review/merge process; until then, any source-write lane that depends on the missing contract remains blocked.

## Exact implementation-plan path set if prerequisites are later completed

This is the existing plan's source/test boundary, recorded to prevent scope drift. It is not a write authorization while the dispositions above remain pending.

| Slice | Planned files | Boundaries |
|---|---|---|
| S1 fixture conformance | `src/gate3/fixturegen.py`; `tests/gate3/test_fixturegen_tkhd_conformance.py`; `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py` | Only the two named digest constants in the existing test file may be rebased; stop on any additional pin change. |
| S2 fact/predicate | `src/gate3/stream_identity.py`; `tests/gate3/test_stream_identity_mapping.py` | Exactly one new pure, stdlib-only Gate-3 module; no I/O. |
| S3 shared gate | `src/vip_fvs/stream_identity_gate.py`; `tests/vip_fvs/test_stream_identity_gate.py` | Sole file-I/O gate; verify probe artifact file digest and derive track count from source bytes. |
| S4 bind | `src/vip_fvs/refinement_adapter.py`; `src/vip_fvs/real_source_service.py`; `tests/gate3/test_stream_namespace_safety.py`; `tests/vip_fvs/test_stream_identity_bind.py` | Adapter call path only. Retain current multi-track refusal when proof is absent. |
| S5 ReviewBundle | `src/vip_fvs/review_bundle.py`; `tests/vip_fvs/test_review_bundle_stream_identity.py` | Metadata-only `tkhd` scan if and only if P-11 is accepted; never parse timing tables here. |

No other source, test, schema, fixture pin, verifier, preview, probe argv, receipt, plan, or evidence files are in this proposed slice. The plan's named new tests are required for TDD but do not authorize changes to unrelated existing expectations.

## Implementation boundary after genuine dispositions

If and only if each applicable P above has an explicit disposition from its accountable authority, the existing plan may execute S1–S5 without broadening scope. S6 verifier hardening, S7/B-11 probe self-binding, A-5/A-6 composition, IT-8, preview/render/export, real media, model/provider activity, reindexing, snapshots, and Gate promotion remain excluded. P-11 refusal removes S5; it does not authorize an alternate consumer path. The plan's RED→GREEN stop guards, two-pin fixture stop guard, source immutability, and review requirements remain binding.

## Exact Owner action if the condition cannot be met

The current conditional approval cannot be completed from repository evidence alone because no separate role appointment or delegation identifies who can provide the required concurrences. The Owner must either:

1. designate the accountable contract-owner identities and obtain their recorded dispositions; or
2. explicitly amend the conditional decision to state that the Repository Owner is acting as the contract owner for each named decision below, with the same technical constraints, and approve the proposed P-8 AGENTS amendment as the Gate-3 contract-owner disposition.

Suggested wording for option 2 (not adopted by this draft):

> “For the bounded A-7 P2 decision and implementation packet only, I, as Repository Owner, also act as the accountable A-7, Gate-3, fixture, A-5, A-12/IT-6, A-1/Root-G contract owner for P-1, P-2/B-9, P-3/B-7, P-4/B-3, P-5/B-5, P-7/B-4, P-8, P-11 and P-12. I adopt the P2 predicate exactly as specified in readiness packet §3; authorize only the listed file scopes; accept no schema, evidence, refusal namespace, verifier, preview or timing-authority changes; approve the fail-closed P-8 amendment shown in this PR; and preserve all listed stop guards. Any contract owner may instead record a refusal or narrower disposition, which controls that slice.”

Even if the Owner makes that amendment, it does not authorize implementation before the amended decision is durably recorded and P-8 is resolved. It does not authorize real-media execution or merge. Independent AI review, if recorded on this PR, is review evidence only and never substitutes for contract-owner approval.
