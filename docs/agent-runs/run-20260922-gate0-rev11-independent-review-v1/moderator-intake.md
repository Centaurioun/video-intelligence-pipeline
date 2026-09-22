# Gate-0 Revision-11 Successor Candidate — Moderator Intake

Date: 2026-09-22

## 1. Frozen subject

Revision-11 proposed review subject:

- commit: `11f210a59175bc351aab766ba1a78a8035bdb72b`
- spec blob: `5808c520de1dbdd7a8823381abe1ce98b1cb7752`
- revision identity: `REVISION 11 — REVISION-10 INDEPENDENT-REVIEW REMEDIATION SUCCESSOR`

New ruling:

- path: `docs/gates/gate0/rulings/2026-09-22-rev10-independent-review-remediation-design-ruling.md`
- blob: `699fa924bdd9a5a229b44e96e7c9d56aa5728958`

Author verification:

- path: `docs/agent-runs/run-20260922-gate0-rev11-remediation-v1/author-final-verification.md`
- blob: `cef00e737357b473df1bc072520396e6e05d2654`

Later freeze-record commit:

- `3425eba55d1fd45d5e3e948578fdce057ae2f362`
- freeze-record blob: `2c19b49548de1e0a74cd11d06b04223c215c4086`

The freeze-record commit is metadata only and is not the review subject.

## 2. Independent intake verification

The author branch resolves exactly to the freeze-record commit.

The proposed review subject is exactly four commits ahead of failed Revision-10 subject
`47f4456ef813c081f26297237a0801358b5da7fe`, with that failed subject as merge base.

Changed paths through the proposed review subject are limited to:

- the recovery Evidence-DAG specification;
- the new Revision-11 successor ruling;
- Revision-11 author-run documentation.

No implementation/code or implementation-plan path changed.

Frozen recovery implementation plan remains:
`827ad4e19f56812562dc93376a36f33204800a8d`.

Canonical `main` remains:
`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

These are intake observations only, not certification.

## 3. Moderator spot checks

The candidate visibly attempts the required Revision-10 review remediations:

- formal successor fields now include `decision_record_id`, `record_class`, `authority`,
  `authority_evidence_class`, and `supersedes` naming the root ruling;
- candidate-time authority checking is separated from future integrated-controller resolution;
- N4a/Tier-1 text now requires the same production boundary/call-site/post-return core under the test oracle;
- oracle implementation is declared test-surface-only with production activation surfaces closed;
- S1 is now verifier-produced and dependency membership/cardinality/order are verifier-derived before freeze;
- P7 uses type-strict plist semantics.

These are only author-side design changes. Reviewers must attempt to falsify them.

## 4. Review portfolio

Use three independent read-only lanes on the same frozen subject.

### RR11-1 — authority / supersession / C² / mechanical-reference
Verify formal supersession, owner-delegated authority shape, candidate-time versus future-controller lifecycle,
C² no-amendment claim, graph/count/reference closure, and static integrity.

### RR11-2 — measurement-origin / test-isolation
Attempt to falsify same-production-core binding, leaf-only oracle substitution, production unreachability,
single-use capability semantics, and P3a/P3b/P4 preservation.

### RR11-3 — dependency-inventory / policy / privacy
Attempt to falsify verifier-derived dependency inventory, S1 ownership/provenance, cardinality/order closure,
type-strict policy equality, later-audit honesty, privacy, and historical-B1 non-resurrection.

All lanes:

- review exactly `11f210a59175bc351aab766ba1a78a8035bdb72b`;
- require spec blob `5808c520de1dbdd7a8823381abe1ce98b1cb7752`;
- write only their own memo;
- do not edit candidate/ruling/plan/code;
- do not implement, build/sign, execute Generation B or live Stage B, call providers/models, or touch protected media.

Moderator will reconcile all three before any owner approval or implementation-plan revision.
