# Independent Review — Digest-Bound Media Source Design

**Run:** `run-20261005-digest-bound-media-source-design`
**Lane:** `design-review` (read-only)
**Final branch:** `codex/digest-bound-media-source-design-20261005`
**Reviewed document HEAD:** `595776bfeb721e92bf742d6f24069fd25c771db5`
**Review status:** `APPROVE_DESIGN`
**Scope:** design artifacts only; no product implementation or tests.

## Strengths

- The live tool input is minted only after expected-digest verification of the private copy; E04 and E05 acquire independently and bind tool/parser evidence to their own attempt and input identity.
- The design separates locator occurrence, verified snapshot bytes, live tool-input capability, and durable descriptive evidence. Serialized evidence cannot recreate a capability.
- The alternatives and adversarial matrix address seek/multi-pass use, descriptor and macOS evidence gaps, same-UID mutation, temporary-file visibility, large-file resource cost, cleanup/crash, concurrency, incorrect input selection, and `MEASURED` evidence binding.
- The design keeps the primitive in `src/vip_fvs/`, names C02 snapshot mechanics as precedent without importing indexer semantics, and preserves E01/E04/E05 evidence-class boundaries.

## Findings and disposition

The first review pass identified three minor clarifications. All were addressed in the final artifacts:

1. Specify atomic owner-only `0700` attempt-directory creation and exclusive no-follow `0600` snapshot-file creation before writing media bytes; do not rely on ambient umask.
2. State that input-byte binding checks are necessary provenance conditions but are not sufficient by themselves to emit `MEASURED`; every existing consumer and canonical-contract predicate still applies.
3. Define handled child supervision/termination and owner-crash behavior: children can write only attempt-private staging; only the owner can publish output or seal evidence; preserve inputs for any surviving child and never promote an orphaned attempt on restart.

The reviewer confirmed these clarifications, found no new actionable issues in the conceptual API field table, and returned **Approve design**. No Critical, Important, or Minor findings remain.

## Attribution and verification limits

The review lane could inspect the artifact contents but could not resolve its supplied pre-reanchor base SHA (`262bbe556ab60fafb8b269a59c65666fccf83df9`) to verify that entire historical diff. The main agent independently confirmed that SHA as a commit, verified it was the parent of the reviewed candidate, and then preserved the candidate branch locally while rebuilding the user-requested branch from synchronized `origin/main`.

At final HEAD, the main agent verified that `origin/main..HEAD` contains exactly five documentation commits and exactly these four artifact paths:

- `docs/superpowers/specs/2026-10-05-digest-bound-media-source-design.md`
- `docs/superpowers/plans/2026-10-05-digest-bound-media-source-plan.md`
- `docs/agent-runs/run-20261005-digest-bound-media-source-design/alternatives.md`
- `docs/agent-runs/run-20261005-digest-bound-media-source-design/independent-review.md`

The reviewer-approved document content was unchanged by the reanchor. Final branch diff, workspace verifier, and secret-audit results are reported in the parent task receipt. The review is a design review and does not certify future product implementation.
