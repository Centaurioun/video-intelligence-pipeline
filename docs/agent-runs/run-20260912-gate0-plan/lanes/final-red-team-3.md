# Gate-0 final red-team review #3 after second remediation

## Lane envelope

- Run/lane: `run-20260912-gate0-plan/final-red-team-3`
- Central question: could two competent implementation agents follow the current plan and produce materially incompatible Gate-0 systems?
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch/worktree: `redteam/run-20260912-gate0-plan-final-3`, isolated sibling worktree
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Write mode: `REVIEW_ONLY`; only this memo is writable
- Scope: planning-only; no implementation, tests, fixtures, media, providers, network, model downloads, or runtime claims

## Reality and authority boundary

The start-of-turn canonical observation was `HEAD == origin/main ==
84dfb6c37bcc25a5e20a022c3b30af0771fa6311`. The original checkout contained a
pre-existing in-progress cherry-pick and dirty planning state; it was not
aborted or modified. This lane was created from that synchronized base, and
the current uncommitted plan/review/memo inputs were copied into the isolated
lane for read-only review. No runtime evidence was created. Decoder behavior,
FFmpeg/PTS behavior, bwrap enforcement, model feasibility, artifact
publication, retention transitions, performance, and replayability are all
`NOT_OBSERVED`.

The review followed `AGENTS.md`, `docs/INDEX.md`, the repository
orchestrator/authority guidance, the issue #6 planning contract,
`docs/implementation-spec-v1.1.md`,
`docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/architecture/ASTRA_DECISION_REGISTER.md`, the architecture refinement
audits, `docs/plans/2026-09-12-gate0-implementation.md`,
`docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md`, and both prior
fresh red-team memos. The plan-writing contract was used as an audit lens for
exact paths, interfaces, and executable checks; it did not authorize plan or
product changes.

## F-03/F-04/F-07/F-10 closure audit

| Finding | Verdict | Evidence and consequence |
|---|---|---|
| F-03 config/runtime/lock/digest identity | **OPEN** | The plan decision at §2.1 is specific (`Python 3.11.9`, `config/gate0/default.json`, `requirements/gate0.lock`, `dependency_lock_digest`, and named runtime observations), but T00 still says to define `config/gate0/profile.yaml` “or an equivalently canonical format” (`docs/plans/...:54`). That is a direct implementation choice left open. The governing v1.1 spec also still calls the input `config.json` (`docs/implementation-spec-v1.1.md:103-105`). The spec’s required-field matrix has no normative run-manifest row for the named runtime/lock fields, and “blas/thread-control digest” is not an exact field name or schema location. Agents can therefore produce different control filenames/formats and incompatible manifest identity records while citing different governing passages. |
| F-04 origin-subtracted rational PTS mapping | **OPEN** | T05 now names `raw PTS r`, `origin PTS o`, `normalized_pts=(r-o)/q`, prohibits floats/pre-rounding, requires `mapping_ref`, and the matrix includes a nonzero-origin oracle. That is a material improvement. It is not a single cross-document contract: the v1.1 field matrix still marks `typed_interval.mapping_ref` optional (`docs/implementation-spec-v1.1.md:321`), while the matching prose makes it required (`:344-355`); the plan does not give the exact serialized rational field names/denominators or a literal integer cross-product equation for the frame/window predicate. `origin_offset`/`window_start` are named but not reduced to one canonical numerator/denominator representation. A direct-normalized implementation and an equivalent-looking stream-tick implementation can still disagree at nonzero origins or non-unit time bases. |
| F-07 vector digest and representation join | **OPEN** | T10 correctly says rank-eligible representations require `vector_digest` in the representation record owned by `run_manifest.json`, failed vectors have a status reason and no digest, and `ranked_candidates.representation_id` is the sole join with no sidecar. However, the governing v1.1 matrix still marks `space/representation.vector_digest` optional (`docs/implementation-spec-v1.1.md:325`), and no normative run-manifest field matrix defines the nested representation-record path. The plan does not fix the digest algorithm/byte scope, canonical float64 encoding, exact descriptor field names, or whether the representation record is required for every arm/status projection. Two agents can persist different digest bytes or manifest shapes while both satisfy the plan’s prose. |
| F-10 task-to-test authority and commands | **OPEN** | The new table at §4 is explicitly called the sole authoritative matrix and does contain per-task owned paths plus exact RED/GREEN and verifier commands. But the same plan still contains a stale task-specific command in the preceding “representative commands” block: `python -m pytest tests/gate0/test_config.py -q # T00 RED/GREEN` (`docs/plans/...:133`), whereas T00 and the authoritative matrix require `tests/gate0/unit/test_config.py` (`:56`, `:156`). The generic block therefore remains a contradictory execution instruction. Also, “same” in the RED → GREEN column is a command identity, not an explicit per-card expected RED failure/fixture and GREEN acceptance contract. Until the stale command is removed or explicitly labeled non-authoritative and the matrix is the only task command surface, independent agents can create different test layouts or treat a non-failing RED as acceptable. |

## Cross-cutting implementation-readiness checks

### Scope and artifact authority — static PASS; runtime NOT_OBSERVED

The plan preserves the planning-only boundary, local-only/provider-neutral Gate
0, source immutability, no cloud/provider/VDF/ASR/UI/scheduler/editor/vector
service, and the exact 13-file result inventory. The explicit v1.1-over-older
12-file authority ruling and target-slot aggregation ruling are present in the
plan. No scope widening was found in this review. The stale `config.json` and
field-matrix conflicts are authority/contract defects, not permission to
invent a new artifact or architecture.

### Target-slot aggregation — CLOSED at plan level

The plan explicitly freezes one auditable row per target slot, preserves
repeated selections, aggregates valid vectors over target slots, and keeps
unique-frame occupancy diagnostic-only. It also requires target conservation.
This is a static contract check only; behavior remains `NOT_OBSERVED`.

### bwrap boundary — CLOSED at plan level; runtime NOT_OBSERVED

The plan names `scripts/gate0-run.sh`, Linux `bwrap --unshare-net
--die-with-parent`, inherited child namespace, read-only policy, executable /
version digest and attestation, no fallback, and exit 20 when unavailable.
The matrix names bwrap-unavailable and child DNS/proxy sentinels. No claim is
made that the boundary actually works in this lane.

### Retention/rollback ownership — CLOSED at plan level; runtime NOT_OBSERVED

T09 assigns policy input to `config/gate0/policy.json`, names all five
retention classes, owns invalidation/rollback events in the failure ledger,
requires the closed sorted affected-artifact set and membership digest, and
keeps cleanup failure in `CLEANUP_PENDING`. Tombstone privacy and source
preservation are explicit. The exact policy/event schema should still be
included in the same normative field authority used to resolve F-03/F-07;
that is a consistency hardening requirement, not evidence of runtime closure.

### Readiness evidence discipline — PASS

The plan and review ledger repeatedly distinguish static/synthetic checks from
runtime evidence and preserve `NOT_OBSERVED` for real corpus, model,
performance, decoder, egress, retention, and replay claims. No production-
ready or implementation-approved claim is supported by this review.

## Required remediation before READY

1. Make one authority ruling for the control input across the plan and v1.1
   spec: use exactly `config/gate0/default.json`; remove `profile.yaml`,
   “equivalently canonical format,” and `config.json` alternatives. Define the
   exact `requirements/gate0.lock` identity, canonical-byte digest algorithm,
   and exact `run_manifest.json` field paths/types for Python, OS, executable,
   lock, config, and BLAS/thread controls.
2. Promote one exact origin-subtracted rational contract into the normative
   field matrix: name raw/origin/normalized values, canonical numerator /
   denominator encoding, the literal integer cross-multiplication predicate,
   required `mapping_ref`, and the nonzero-origin oracle. Remove the optional
   `mapping_ref` contradiction.
3. Promote vector persistence into the normative representation schema:
   require `vector_digest` for every rank-eligible representation, define its
   canonical float64 byte scope/algorithm and descriptor field names inside
   `run_manifest.json`, and state that `representation_id` is the sole
   ranked-candidate join; define the failed/zero/non-finite exception.
4. Delete or relabel the stale `tests/gate0/test_config.py` command and make
   the §4 matrix the only authoritative task-to-test command surface. Give
   each RED/GREEN row an explicit expected RED failure and GREEN acceptance,
   while retaining one exact verifier command per task.

## Verdict

**NEEDS_WORK**

The second remediation substantially improved the plan and closed the
implementation-level intent of the four named residuals, but it did not close
their governing-document and executable-command contradictions. Two competent
agents can still produce materially incompatible config/runtime identities,
mapping/interval schemas, vector digest bytes/manifest shapes, and test
layouts. The plan is not ready for execution review until the four consistency
remediations above are integrated and a fresh red-team pass confirms them.

This is not an implementation approval, production-readiness certification,
or runtime result. All runtime claims are `NOT_OBSERVED`.

## Lane disposition

- Candidate files changed: this memo only.
- Implementation/tests/media/providers/network/model downloads: none.
- Required re-assessment: yes, after the canonical authority/schema/command
  edits.
