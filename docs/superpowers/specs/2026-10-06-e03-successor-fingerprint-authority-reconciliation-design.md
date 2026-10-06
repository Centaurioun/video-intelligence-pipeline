# E03 Successor Fingerprint Authority Reconciliation — Design

**Date:** 2026-10-06  
**Status:** APPROVED_FOR_IMPLEMENTATION  
**Scope:** Shared-authority reconciliation required to reopen Area E at H3-E03  
**Canonical main observed:** `9f95b25f93cf6e5011b966209d882bc0fb2e60e6`  
**Area E terminal coordination head observed:** `b6329ee03474965c24adfa5bf2a155858c41d2cf`

## 1. Intent

Unblock H3-E03 without widening Area E's product authority, rewriting frozen historical cores, mutating canonical `main` directly, or treating Area E's non-authoritative proposal as shared authority.

The accepted H3-E02-R candidate changed two contracts consumed by H3-E03:

- `vip_fvs_review_bundle`
  - old: `7224d355e885f7bcedaf82b095e9b3c51f44657d`
  - accepted successor: `a9864ca780cf0fb1022a4af66dffdd05fb0fba67`
- `vip_fvs_human_decision`
  - old: `91a442e74b8109aaa195a422c7b7e1d46039f5c7`
  - accepted successor: `ab57eede1c435d8d209f3a6160338876152199e0`

The successor values are bound to accepted candidate:

- H3-E02-R SHA: `e18984fb747b1afba81bbd9eedf6c934aa47d240`
- tree: `21804c960b27bd7a6e0102b0e965e4fa96bf6270`
- base MAT1 SHA: `08f90528a04aa0188ac6df6c66f2989abd8ea0ed`
- base MAT1 tree: `287e65f7c10e42f560b5f61ea39731c12daaeb33`
- exact H3-E01 dependency source: `fe8bb575866522939d93a535ff1dab132bd25c4f`
- exact H3-E01 dependency tree: `63688e31fb063509ad23c64551dee519e2997b14`

## 2. Governing evidence

Area E produced and verified:

- terminal state: `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`
- seam request: `REQ-20261006-E-SEAM-0001`
- E03 proposal status: `VERIFIED_PROPOSAL_NOT_APPLIED`
- H3-E02-R review: `APPROVE`
- H3-E02-R exact verification: `VERIFIED_PASS`
- focused H3-E02-R suite: `56 passed`
- historical v1 compatibility: `VERIFIED`

The seam request explicitly permits either:
1. serialized shared-authority adoption, or
2. a newer explicit H3-E03 launch overlay authorizing task-local rebinding.

## 3. Approaches considered

### A. Mutate frozen H3-E03 core and global contract registry

Rejected.

This would rewrite a frozen task contract merely because launch-time dependency fingerprints advanced. The repository's controller rules say Frozen Cores should not be regenerated for ordinary contract deltas. It also creates unnecessary blast radius for unrelated consumers.

### B. Update the global contract registry only

Rejected for this transition.

A global registry update would advertise the two E02-R successor blobs to every consumer even though the immediate verified need is H3-E03. It also does not, by itself, record the exact H3-E02-R dependency head and task-local launch decision required for deterministic E03 startup.

### C. Create a new H3-E03 successor launch overlay with explicit task-local rebinding

**Recommended.**

Create a new immutable/versioned H3-E03 launch overlay that:

- keeps the frozen core unchanged;
- binds `H3-E02` to accepted H3-E02-R candidate `e18984fb...`;
- preserves accepted H3-E01 dependency authority;
- records both successor fingerprints as reconciled task-local contract deltas;
- marks `REQ-20261006-E-SEAM-0001` satisfied by this explicit newer launch authority;
- supplies a fresh execution branch name but does not itself launch a writer;
- leaves canonical `main`, the historical registry, and old overlay untouched;
- remains reversible by simply not adopting/using the new overlay.

This is the smallest authority change that satisfies the seam request.

## 4. Authority model

The new overlay is a **forward-only launch authority**, not retroactive history.

It MUST NOT:

- rewrite `.orchestration/remaining-work/prompts/H3-E03/core.json` or `core.md`;
- edit or delete `overlay-successor-001.json`;
- mutate `.orchestration/remaining-work/atlas/contract-registry.json`;
- change accepted E02-R product code;
- grant production/export eligibility;
- authorize protected/archive-media execution;
- authorize provider/cloud calls or model downloads;
- promote any Gate;
- integrate to canonical `main`.

The exact two rebinding values must be derived from the accepted E02-R candidate and independently remeasured before the overlay is accepted.

## 5. Proposed successor overlay

Create:

`.orchestration/remaining-work/prompts/H3-E03/overlay-successor-002.json`

Required content semantics:

- `schema_version = remaining-work-launch-overlay.v1`
- `task_id = H3-E03`
- version string indicating E02-R successor-fingerprint reconciliation
- `dependency_heads.H3-E01` = `fe8bb575866522939d93a535ff1dab132bd25c4f`
- `dependency_heads.H3-E02` = `e18984fb747b1afba81bbd9eedf6c934aa47d240`
- no unresolved E02 dependency placeholder
- `contract_deltas = []` after reconciliation
- `reconciled_contract_deltas` includes:
  - `vip_fvs_review_bundle = a9864ca780cf0fb1022a4af66dffdd05fb0fba67`
  - `vip_fvs_human_decision = ab57eede1c435d8d209f3a6160338876152199e0`
- each delta cites the accepted candidate SHA/path and E03 seam request
- `open_problem_ids = []` only if all guards pass
- execution branch remains `NOT_LAUNCHED` in the authority artifact
- resolved model identity remains unset/not-observed until the E Main Controller creates the NEW Goal and dispatches a writer

The overlay MAY carry the unchanged H3-E03 consumed-contract fingerprints for `canonical_contracts`, `gate3_plan`, `vip_fvs_editorial_plan`, and `vip_fvs_real_plan` as explicit guards.

## 6. Acceptance guards

Before the successor overlay can be treated as shared launch authority, independently verify:

1. `controller/area/E` still contains terminal receipt for the same accepted E02-R candidate.
2. The accepted H3-E01 dependency authority still resolves to SHA `fe8bb575866522939d93a535ff1dab132bd25c4f` / tree `63688e31fb063509ad23c64551dee519e2997b14`.
3. `implementation/h3-e02-r-20261006-g05` contains candidate `e18984fb...` and candidate tree `21804c9...`.
4. `git rev-parse e18984fb...:src/vip_fvs/review_bundle.py` equals `a9864ca...`.
5. `git rev-parse e18984fb...:src/vip_fvs/human_decision.py` equals `ab57eede...`.
6. H3-E03 frozen core still consumes the prior two fingerprints, proving a real delta exists.
7. All four other H3-E03 consumed contract fingerprints remain unchanged.
8. The old H3-E03 overlay remains immutable.
9. The successor overlay contains no product write authority and no canonical-main integration instruction.
10. JSON parses and the launch-overlay structural expectations used by current controller tooling are satisfied.
11. Independent review returns no Critical/Important authority finding.
12. Exact verification confirms the overlay points only at accepted immutable dependency evidence.

Failure of any guard leaves E03 blocked.

## 7. Execution after authority acceptance

Once the successor overlay is accepted:

1. Return an immutable RESPONSE to `REQ-20261006-E-SEAM-0001` from the shared-authority reconciliation ref.
2. Keep the completed Area E Goal terminal; do not steer it.
3. Start a **NEW Goal** on the same E Main Controller instance.
4. The NEW Goal must first fresh-fetch:
   - canonical `main`;
   - Area E coordination ref;
   - accepted H3-E02-R candidate;
   - successor overlay authority.
5. Reconcile H3-E03 preflight against the new overlay.
6. Only then dispatch H3-E03.
7. Use rolling-frontier scheduling: parallelize genuinely disjoint H4 shards, review, and verification when their immutable inputs exist; serialize only real dependency/write-domain conflicts.
8. H3-E04 and H3-E05 remain hard-dependent on accepted E03/E04 milestones respectively.

## 8. Failure and rollback behavior

This design is intentionally non-destructive.

If later review rejects the successor overlay:

- do not delete or rewrite it;
- mark it rejected/superseded in a durable reconciliation receipt;
- leave E03 blocked;
- create a later successor overlay only after a new verified authority decision.

No force push, reset, cleanup, or historical rewrite is permitted.

## 9. Alternatives reconsideration triggers

Reconsider global registry adoption only if:

- a second independent consumer requires the same two successor fingerprints;
- the Frozen Atlas controller requires global registry convergence before multiple downstream tasks can launch; or
- task-local overlays create inconsistent contract identity across independently accepted consumers.

Until one of those conditions is observed, task-local rebinding is preferred.

## 10. Six-Cycle refinement record

This design was refined through six bounded checks:

1. **Scope:** reduced the change to the E03 authority seam only.
2. **Authority:** preserved frozen core/history and separated shared authority from Area E operational evidence.
3. **Dependency:** pinned exact accepted E02-R SHA/tree and required H3-E01 lineage preservation.
4. **Reversibility:** chose additive successor overlay rather than destructive/global mutation.
5. **Falsification:** added exact fingerprint, unchanged-contract, immutability, and independent-review guards.
6. **Handoff:** specified NEW Goal semantics for the same E Main Controller and kept E04/E05 hard gates intact.

## 11. Success criterion

The design succeeds when there is one durable, independently verified successor launch authority that makes H3-E03 transition-ready without changing frozen historical authority, canonical main, or unrelated consumers.
