# Gate-0 Revision-12 Successor Candidate — Moderator Intake

Date: 2026-09-22

## 1. Frozen subject

Revision-12 proposed review subject:

- commit: `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`
- spec blob: `2bb3813fbabbd2022d7cc174b276e608115af0e9`
- revision identity: `REVISION 12 — RR11 OWNER-DECISION REMEDIATION SUCCESSOR`

New successor ruling:

- path: `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md`
- blob: `6d74229390e720945b31408ab80995a86168505a`

Author verification:

- path: `docs/agent-runs/run-20260922-gate0-rev12-remediation-v1/author-final-verification.md`
- blob: `696d60b6424f04a6c6123cba16c15cc35bbd93a1`

Later freeze-record commit:

- `4385ee104efe47276dca81b70d6316ae52e300d4`
- freeze-record blob: `024e9c69a040d22f5d83303699127d2a918d3f42`

The freeze-record commit is metadata only and is not the review subject.

## 2. Independent intake verification

The author branch resolves exactly to the freeze-record commit.

The proposed review subject is four commits ahead of Revision-11 subject
`11f210a59175bc351aab766ba1a78a8035bdb72b`, with that Revision-11 subject as merge base.

Changed tracked paths through the review subject are limited to:

- the recovery Evidence-DAG specification;
- the new Revision-12 successor ruling;
- Revision-12 author-run documentation.

No implementation/code or implementation-plan path changed.

Frozen recovery implementation plan remains:
`827ad4e19f56812562dc93376a36f33204800a8d`.

Canonical `main` remains:
`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

Owner-approved architecture record:

- commit: `164bec97f720683504bc740c6b4a0abccc85def9`
- blob: `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`
- architecture: `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

These are intake observations only, not certification.

## 3. Moderator semantic spot checks

Revision 12 visibly attempts the requested remediation:

- canonical successor projection now includes bounded supersession scope;
- authority checking distinguishes candidate-lineage, separately pinned immutable objects and future controller evaluation;
- production oracle/measurer negative inspection includes programmatic interfaces;
- dependency seed identities are verifier-resolved against governed S3/S4 surfaces;
- one deterministic static Mach-O fixed-point algorithm is defined;
- system-domain exclusion is closed to `/usr/lib` and `/System/Library`;
- open-ended host/tree scans and runtime traces are prohibited as dependency authority;
- cross-family de-duplication/family precedence/order are explicit;
- production optional-seed registry is `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

The empty optional-seed registry is a high-risk review point. The candidate argues that repository history shows special handling for `mpg123` and `zstd`, but retained evidence does not establish either as individually required by the supported FFmpeg stack. Review must test whether empty-registry fail-closedness is actually compatible with the approved architecture and existing evidence, rather than accepting this author inference.

## 4. Independent review portfolio

Use three read-only lanes on exactly the same frozen subject.

### RR12-1 — authority / supersession / C² / mechanical
Verify formal and canonical-record equality, pinned-object semantics, owner-decision incorporation, C² compatibility and complete graph/predicate/reference closure.

### RR12-2 — measurement-origin / production-interface isolation
Attempt to falsify the expanded production-unreachability model, especially callable/DI/factory/registry/setter/import/global selector surfaces while preserving same-production-core and one-shot closure.

### RR12-3 — verifier seed / Mach-O dependency closure / optional-seed policy
Attempt to falsify seed authority, S3/S4 coherence, exact Mach-O graph semantics, system exclusion, optional/dlopen treatment, empty production optional registry, cross-family de-duplication, family assignment, ordering, later-audit honesty and privacy.

All lanes:

- review exactly `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`;
- require spec blob `2bb3813fbabbd2022d7cc174b276e608115af0e9`;
- write only their own memo;
- do not edit candidate/ruling/plan/code;
- do not implement, execute `otool`, build/sign, execute Generation B/live Stage B, call providers/models, download dependencies, or touch protected media.

Moderator will reconcile all returns before any owner approval or implementation-plan revision.
