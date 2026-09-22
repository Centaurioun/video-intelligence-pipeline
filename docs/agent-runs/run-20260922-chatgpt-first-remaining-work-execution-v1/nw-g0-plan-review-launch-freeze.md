# NW-G0-PLAN — Independent Review Launch Freeze

**Status:** READY FOR THREE-WAY INDEPENDENT PLAN REVIEW  
**Owner-approved next-wave launch:** `planning/chatgpt-first-remaining-work-v1@c883cb65f4d618af2ddb812d3b045038ec2b7c23`

## Frozen review subject

- Gate-0 authority base: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Author branch: `chatgpt/gate0-plan-revision-v1`
- Candidate head: `1cf72c581286f3555a45b0ec2deda597d030ee42`
- Plan freeze commit: `372557d1b6632453f5d6590c84e68fac92aa111b`
- Plan path: `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`
- Candidate plan blob: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`
- Broken predecessor freeze: `7e849a4f76060b05961c2b6041a267db6fb0f6bf`
- Broken predecessor plan blob: `827ad4e19f56812562dc93376a36f33204800a8d`
- Governing certified revision-7 design freeze: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Governing design blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

The plan was frozen at `372557d1...`. The later candidate-head commit adds only author-run evidence files; the plan file is unchanged between the freeze and candidate head.

## Independent coordinator checks before launch

- author branch remote head equals `1cf72c581286f3555a45b0ec2deda597d030ee42`;
- Gate-0 controller remains `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`;
- canonical main remains `12e3b199591511f46c9e885008ad69237f462fb7`;
- candidate is descendant of the exact Gate-0 controller base;
- candidate diff changes only the canonical plan path plus the author-run package; no `src/**`, test implementation, schema, media, provider/model state, controller or main content is modified;
- freeze-to-head delta changes only author-run evidence files.

These checks do not certify plan correctness.

## Review topology

Three independent fresh Sol/High reviewers run in parallel:

1. **G0-R1 — Spec / blocker / traceability**
   - branch: `review/nw-g0-plan-spec-v1`
   - focus: certified revision-7 conformance, PB-1..PB-12 closure, traceability, plan decision non-widening.

2. **G0-R2 — Executability / TDD / interfaces**
   - branch: `review/nw-g0-plan-executability-v1`
   - focus: executable task sequencing, RED/GREEN validity, symbols/interfaces, fixtures, commit ownership, plan arithmetic, implementability without hidden architecture discovery.

3. **G0-R3 — Authority / safety / environment**
   - branch: `review/nw-g0-plan-authority-v1`
   - focus: authority separation, no implementation-by-plan-approval, runtime/live-probe gating, Mac/portable separation, privacy/security boundaries, no prohibited execution.

All review branches start from the Gate-0 controller base and write review evidence only.

## Gate to owner plan review

The plan is not owner-review-ready merely because the author self-review passed.

After all three independent reviews, a coordinator adjudication must establish:
- no material blocker remains;
- any non-blocking findings are explicitly preserved;
- one exact plan blob remains the review subject.

Implementation remains unauthorized throughout.
