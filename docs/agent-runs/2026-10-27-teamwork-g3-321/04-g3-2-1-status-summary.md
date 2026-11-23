# G3.2.1 Status Summary — Contract Decision Proposal

**Status:** `CONTRACT_BLOCKED — PROPOSED_NOT_ADOPTED`
**Proposal base:** `main@e98660b32078ac163b7b74655651bc55ad8315d3`
**Goal 5 publication receipt:** the documentation-only proposal candidate at tree `be56cae187ac28b21fb134a9ceffdfa6cd408153` received a native independent technical `PASS` in reviewer thread `01a17db7-e2b7-7c93-a0ca-39b45fec9a38` and was published as SSH-signed commit `547ba860fd3c47b87133e4aee992db7e70dd4f5e` on draft PR #231. GitHub verified the signature as valid; all eight Actions checks and GitGuardian succeeded on that exact head. The reviewer ran no tests. No product implementation or Goal 5 acceptance tests were added or explicitly run; automatic PR CI ran existing synthetic suites on the published head, as recorded in the PR handoff. No schema, Gate-0, WBS or real-pilot activity occurred for Goal 5. The historical 92-test receipt is not evidence for this proposal.

## Decision state

The current source has identity and grouping primitives, but no approved cross-Gate admission contract. `MultiSourceManifest` can bind the entries it receives; it does not prove eval+dev corpus completeness, trusted issuance, complete relation coverage or label isolation. `relation_components` groups supplied relations; it does not authenticate or complete them. Gate-0 gold construction validates Gate-0 record shape; it does not establish consumption-time rejection of Gate-3 origin.

The revised packet proposes 9 Owner decision items (A-1 through A-9), 11 refusal codes, 36 synthetic acceptance cases and a 28-key proposed attestation projection. The contract recommendations remain `PROPOSED_NOT_ADOPTED` except the previously accepted A-4 fail-closed policy principle only; none is an implementation result.

## Resolutions proposed

- **Completeness / authority:** require a frozen-run → accepted inventory → exact split allocation → separate eval/dev membership → relation and label artifacts → Owner/rights provenance chain; recompute each artifact digest and cross-check exact membership. Missing accepted artifacts or trust anchor refuse closed. No new global database.
- **Candidate / relations:** a real candidate requires authorization-bound revision identity and authoritative relation coverage. Build the transitive graph from complete, provenance-bound evidence; caller-supplied edges or no edges are not proof of no relationship.
- **Attestation:** separate byte comparison, declared-relation checks, issuer authenticity, transform equivalence and judgment-isolation statuses. A self-digest is integrity only. Preserve the five repository evidence classes. Pinned timestamp yields reproducible bytes; changing `checked_at` changes full artifact bytes while the deterministic input projection can remain stable.
- **Judgments:** propose a Gate-0 consumption-time origin/domain refusal, but require a separate Owner decision and exact Gate-0 source/schema grant before any implementation.
- **Hooks:** a later grant must name the pure module/tests, CLI index/prepare/run, direct coordinator/service, multi-source index/reconcile/recovery, downstream `preview-real`, report/receipt linkage and (if selected) authorization/preview schema paths. Admission must run before candidate content read, snapshot, model/FFmpeg, index mutation or output write; batch refusal must be atomic. Prebuilt runtimes/snapshots cannot support a pre-construction/pre-capture claim.

## Verification boundary

The baseline receipt in `03-reference-baseline-receipt.md` is historical evidence from the earlier proposal at its recorded commit and environment. It is not a test of these revised documents, proposed tests, current main, or implementation. The check results above apply only to published head `547ba860fd3c47b87133e4aee992db7e70dd4f5e`; any later documentation-only head requires its own exact-head status check before its results are stated.

## Next

The proposal-review Goal's exact candidate received independent review and publication checks as recorded above; the current PR description carries the exact publication handoff. The Repository Owner must decide the A-1…A-9 proposal before any implementation Goal. Even approval of this proposal requires a separate implementation Goal, an executable plan, and exact exclusive write grants. Until then G3.2.1 stays blocked; no WBS checkmark or Gate promotion is warranted.
