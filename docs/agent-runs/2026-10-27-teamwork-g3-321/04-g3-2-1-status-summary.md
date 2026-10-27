# G3.2.1 Status Summary — Contract Decision Proposal

**Status:** `CONTRACT_BLOCKED — PROPOSED_NOT_ADOPTED`
**Proposal base:** `main@e98660b32078ac163b7b74655651bc55ad8315d3`
**Current work:** documentation-only hardening of draft PR #231 after an independent reviewer returned `REVISE` on published head `e0d6eec590ef945c2ca17852e28c5caa51cde061`. The cited path/mapping/semantics findings are corrected in this revision; final independent review of the corrected published head remains outstanding. No product implementation or tests, schema, Gate-0, WBS or real-pilot activity occurred in this revision.

## Decision state

The current source has identity and grouping primitives, but no approved cross-Gate admission contract. `MultiSourceManifest` can bind the entries it receives; it does not prove eval+dev corpus completeness, trusted issuance, complete relation coverage or label isolation. `relation_components` groups supplied relations; it does not authenticate or complete them. Gate-0 gold construction validates Gate-0 record shape; it does not establish consumption-time rejection of Gate-3 origin.

The revised packet proposes 9 Owner decision items (A-1 through A-9), 11 refusal codes, 36 synthetic acceptance cases and a 28-key proposed attestation projection. All are `PROPOSED_NOT_ADOPTED`; none is an implementation result.

## Resolutions proposed

- **Completeness / authority:** require a frozen-run → accepted inventory → exact split allocation → separate eval/dev membership → relation and label artifacts → Owner/rights provenance chain; recompute each artifact digest and cross-check exact membership. Missing accepted artifacts or trust anchor refuse closed. No new global database.
- **Candidate / relations:** a real candidate requires authorization-bound revision identity and authoritative relation coverage. Build the transitive graph from complete, provenance-bound evidence; caller-supplied edges or no edges are not proof of no relationship.
- **Attestation:** separate byte comparison, declared-relation checks, issuer authenticity, transform equivalence and judgment-isolation statuses. A self-digest is integrity only. Preserve the five repository evidence classes. Pinned timestamp yields reproducible bytes; changing `checked_at` changes full artifact bytes while the deterministic input projection can remain stable.
- **Judgments:** propose a Gate-0 consumption-time origin/domain refusal, but require a separate Owner decision and exact Gate-0 source/schema grant before any implementation.
- **Hooks:** a later grant must name the pure module/tests, CLI index/prepare/run, direct coordinator/service, multi-source index/reconcile/recovery, downstream `preview-real`, report/receipt linkage and (if selected) authorization/preview schema paths. Admission must run before candidate content read, snapshot, model/FFmpeg, index mutation or output write; batch refusal must be atomic. Prebuilt runtimes/snapshots cannot support a pre-construction/pre-capture claim.

## Verification boundary

The baseline receipt in `03-reference-baseline-receipt.md` is historical evidence from the earlier proposal at its recorded commit and environment. It is not a test of these revised documents, proposed tests, current main, or implementation. Current PR #231 check results apply only to the exact head SHA reported by GitHub; no new CI result is claimed until a new head is published and checks complete.

## Next

The Repository Owner must decide the exact A-1…A-9 matrix version at the current PR head. The final independent exact-head review and applicable new-head checks must be recorded before this proposal-review Goal concludes. Even approval of this proposal requires a separate implementation Goal, an executable plan, and exact exclusive write grants. Until then G3.2.1 stays blocked; no WBS checkmark or Gate promotion is warranted.
