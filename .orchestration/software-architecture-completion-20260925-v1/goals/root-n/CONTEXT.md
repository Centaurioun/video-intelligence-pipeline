# Root N — Software Torrent Integrator — Frozen Convergence Context

Status: `IMPLEMENTATION_AUTHORIZED` — owner-approved Root-N written spec and implementation plan.
Terminal success state: `ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`.
Root O has **NOT** been performed or consumed in this epoch.

This record is durable execution context, not a claim of Gate promotion, production
readiness, canonical-main integration, or real-archive reliability.

## 1. Authority identity

| Field | Value |
| --- | --- |
| `root_id` | `root-n-software-torrent-integrator` |
| `goal_id` | `goal-20260925-root-n-software-torrent-integrator` |
| execution branch | `execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator` |
| worktree | `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-n` |
| frozen base / `N_BASE` | `72c71b7474968fa2dc88ecf9145489226a4cc986` (canonical `main`) |
| `ROOT_N_ADMIN_AUTHORITY_SHA` | `da477b047d6e3904437479ba4772fbff6581c54d` |
| admin branch | `execution/execution-portfolio-20260924-v1/bootstrap` |
| admin base inspected | `41b5db6e677787ec88e0355dd70ea8fff10177db` |
| portfolio anchor (unchanged) | `b54f6e2d19cb8b080477669705c115865553034c` |

## 2. Approved Root-N artifacts

| Artifact | Path | Blob |
| --- | --- | --- |
| written spec | `docs/superpowers/specs/2026-09-26-root-n-software-torrent-integrator-design.md` | `004bbc7e37a9ff0edfb9dc1269283e171552bee5` |
| implementation plan | `docs/superpowers/plans/2026-09-26-root-n-software-torrent-integrator-implementation-plan.md` | `57721d79ea9bf9ad787bb3a8f56c027eb1fca510` |
| immutable inputs manifest | `docs/handoffs/software-architecture-completion-20260925-v1/root-n/IMMUTABLE_INPUTS.json` | `b9501ae504c77329a4fefd8da159800871327429` |
| Lane-D adjudication | `docs/handoffs/software-architecture-completion-20260925-v1/ROOT_N_LANE_D_ADJUDICATION.md` | `6bdc95c6860338930b83cde7d06d8193641f8534` |
| fresh-session Root-N handoff | `docs/handoffs/software-architecture-completion-20260925-v1/CHATGPT_FRESH_SESSION_ROOT_N_HANDOFF.md` | `31519fd4b7e5b0017c62e9c3918d908fe810da87` |
| admin authority record | `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-software-torrent-integrator-authorization-20260926-v1.json` | see `ROOT_N_ADMIN_AUTHORITY_SHA` |
| admin task packet | `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260925-root-n-software-torrent-integrator/task-packet.json` | see `ROOT_N_ADMIN_AUTHORITY_SHA` |

Authority carry ref: `planning/software-architecture-torrent-completion-v1@12fe5063ddf5851e8fe40311eec5bb2df01304af`.

## 3. Frozen builder inputs

Integration order is exactly `I -> J -> K -> L -> M`, history-preserving
(`--no-ff`). No squash, no tree overlay, no cherry-pick substitute history, no
manual replay of K changes from L. K-before-L ancestry is preserved and re-proved
immediately before the L merge.

| Root | durable head | product terminal | acceptance review blob |
| --- | --- | --- | --- |
| I | `9a71350365d94e296255991d9628aeaf213bf459` | `49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f` | `abacd1667100ff8e51e351daeffb8da126ce2555` |
| J | `5cc12163cb251b3fc0b48d5785f5690a1701342e` | `bf861a9de7925f91aecdb9c88ffda026864f0c55` | `c5f510fa96670678f2e82af98f21186570859060` |
| K | `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` | `ba4e0f84d957c048fd77f6b48e32506fd5975b73` | `a70bd4a980794a40e0eb4161b1108ce4fa44cd09` |
| L | `10d496d723fcee601fe6e274e5325a3591fb74a9` | `a04daad5a6494328d06561c8984fcb28a841d220` | `8fdc9e4ed907afef75e25c4dcf4c615160df0685` |
| M | `b6265e3d758b7d66937852165f7432f78b22a170` | `ead6206a449c39ed8396220f1a6340ba56dc4f87` | `b176e4a66cc8e123420b587794edb14978fb7ece` |

Frozen K public-interface digest:
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`.

The stale Root-L top-level handoff field `a951...` is **NOT** authoritative. The
accepted Root-L product terminal `a04daad5a6494328d06561c8984fcb28a841d220` is.

## 4. Root-N exact write surface

Product source mutation (exactly two paths):

- `src/vip_fvs/source_adapter.py` — DEF-8 cross-binding seam
- `src/vip_fvs/coordinator.py` — A-prime receipt call wiring

Test mutation (exactly three paths):

- `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py` (create)
- `tests/gate3/test_receipt_authoritative_subject_binding.py` (modify)
- `tests/gate3/test_receipt_honest_path_preservation.py` (modify)

Durable orchestration evidence (exactly six paths):

- `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/CONTEXT.md`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/REPAIR_EVIDENCE.json`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/PROBLEMS.json`
- `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json`

Source-presence/current-root authority paths (presence only, **not** redesign
permission; they are carried unchanged from the accepted L product surface):

- `src/gate1/schema_validator.py`
- `src/gate2/artifacts.py`
- `src/gate2/decision.py`
- `src/gate2/faults.py`
- `src/gate2/recovery.py`
- `src/gate2/verify.py`

Any need for an unlisted product/test/admin/orchestration path is a STOP
condition → `BLOCKED_AUTHORITY_SCOPE`.

## 5. Read-only paths

- `scripts/verify-workspace.sh`
- `src/gate3/functional_prototype.py`
- `src/gate3/receipt.py`
- `src/gate3/evidence.py`
- `src/gate3/refinement.py`
- `src/gate3/qc.py`
- canonical `main`
- all I/J/K/L/M builder branches

`scripts/verify-workspace.sh` is **not** edited in Root N. The admin projection
is additive and exact: one Root-N root slot, one Root-N task packet, one Root-N
owner expansion authority record. No wildcard `src/**`. No wildcard `tests/**`.
No "whatever exists is authorized" rule. No branch-is-main weakening.

## 6. Prohibited scope

No canonical-main mutation or merge. No provider/model/cloud calls. No model
downloads. No dependency installation (pip/Homebrew/equivalent). No
protected/archive media. No real archive execution. No production render/export.
No Gate promotion. No runtime-policy expansion. No executable allow-list
architecture. No hostile whole-manifest trust-anchor architecture. No Chapter-2
benchmark/scientific protocol work. No Root-O cold review. No destructive Git:
no force push, hard reset, `git clean`, accepted-history rebase, reflog
expiration, pruning, or deletion of failed evidence states.

## 7. Lane-D ruling (owner-accepted)

```text
ROOT_N_D_RESOLUTION = ACCEPTED

VIP_FVS_COORDINATOR:
  CLAIMABILITY_CAPABLE = YES
  ROOT_N_CHANGE = authoritative_subject_record=authoritative
  NEW_RESOLVER = NO

GATE3_FUNCTIONAL_PROTOTYPE:
  ROOT_N_DISPOSITION = DIAGNOSTIC_ONLY_NONCLAIMABLE
  ROOT_N_AUTHORITY_WIRING = PROHIBITED
  FUTURE_CLAIMABILITY_REQUIRES_SEPARATE_ARCHITECTURE_APPROVAL = YES
  FUTURE_CFR_MAPPING = rec
  FUTURE_VFR_RECEIPT_AXIS_MAPPING = crec

A_PRIME_SEMANTICS:
  WEAKENING = PROHIBITED
  ADVISORY_BYPASS = PROHIBITED
  NOMINAL_FPS_EQUIVALENCE = PROHIBITED
  EVIDENCE_TAXONOMY_CHANGE = PROHIBITED
```

Evidence availability is not authority consumption. `functional_prototype.py`
holds a valid refinement record and deliberately does not consume it as
claimability authority. That omission is now explicit, documented, and tested.

## 8. DEF-8 scope

Implement the approved narrow cross-binding bridge in `src/vip_fvs/source_adapter.py`:

```python
bind_prepared_real_source(
    prepared: RealSourcePreparationResult,
    *,
    inventory: InventoryPayload,
    policy: PolicyDecision,
    inventory_envelope: ArtifactEnvelope | None = None,
) -> SourceBinding
```

Root G provides measured preparation evidence. Gate 0 provides canonical
inventory/policy/custody authority. Root K consumes `SourceBinding`. This is a
cross-binding seam only.

Must not: fabricate `PolicyDecision`; reinterpret Root-G authorization as Gate-0
policy; mint inventory; normalize revision IDs; turn content digests into
revisions; change `SourceBinding` fields; change K public signatures; add the
helper to `K_INTERFACE_SURFACE`; use semantic/provider timestamps as exact
temporal authority.

Use the existing sealed ReviewBundle reader `vip_fvs.review_bundle.load_review_bundle`.
Rehash live source bytes. Finish the honest path through
`order_source_bindings((binding,))[0]`. Retain later use-time policy recheck.

## 9. Checkpoint vocabulary

Logical checkpoint names are metadata only. Shell commands must resolve the
recorded SHA from `MERGE_CHECKPOINTS.json`; a logical label is never a Git tag or
ref.

`N_BASE`, `AFTER_I`, `AFTER_J`, `AFTER_K`, `AFTER_L`,
`AFTER_M_PRE_REPAIR_UNION`, `AFTER_DEF8_REPAIR`,
`AFTER_APRIME_COORDINATOR_REPAIR`, `SOFTWARE_INTEGRATION_CANDIDATE`,
`CLOSEOUT_HEAD`.

Each accepted checkpoint is verified, committed where appropriate, pushed
non-force, fetched back, and proven local SHA == remote SHA before being consumed
as a dependency.

## 10. Non-claims

- Evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`,
  `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` remains a
  status/availability condition, not an evidence class.
- Exact temporal work uses source-native PTS/timebase only. A VFR frame is never
  inferred as seconds × nominal FPS.
- Source media is immutable and is not rewritten, canonicalized, demoted,
  excluded, or scheduler-skipped.
- Gate 0 remains local-only and synthetic/generated for Root-N execution.
