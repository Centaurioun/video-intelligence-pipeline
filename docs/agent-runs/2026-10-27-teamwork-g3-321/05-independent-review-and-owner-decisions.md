# G3.2.1 Independent Review and Owner Decision Record

**Status:** `CONTRACT_BLOCKED — PROPOSED_NOT_ADOPTED`
**Review scope:** published documentation candidate at `e0d6eec590ef945c2ca17852e28c5caa51cde061`, followed by bounded documentation-only corrections in this revision.
**Authority:** evidence and recommendations only. This record adopts no contract, grants no implementation path, and authorizes no Gate promotion or real-pilot work.

## 1. Independent exact-head review disposition

A separate native Codex reviewer thread (`01a17db7-e2b7-7c93-a0ca-39b45fec9a38`, requested as read-only Luna medium review) inspected exact published head `e0d6eec590ef945c2ca17852e28c5caa51cde061`. Its verdict was **REVISE**, not approval. It identified two blocking path-grant omissions and three bounded consistency/semantics issues. The final independent review of the corrected, published head remains outstanding; the first review is not a pass or certification.

Corrections in this revision address the review findings by:

1. Adding `src/vip_fvs/real_source_service.py::prepare_real_source` and its existing unit test to A-1's later path grant. This API accepts a runtime object, so the proposal claims refusal before capture/processing/writes, not before a caller's prior runtime construction.
2. Adding `src/gate0/execution.py` and `src/gate0/evaluation.py` to A-9, naming the persisted-gold load/evaluation path, schema, and current focused test paths. A-9 remains a separate proposed decision and exact future grant.
3. Mapping cases 2, 3, and 6 to their exact refusal codes, assigning case 10 an exact proposed code, and correcting the stale statement about the live PR description.
4. Defining the proposed 28-key digest projection and status semantics while keeping all status vocabulary unadopted and preserving `NOT_OBSERVED` for unsupported claims.
5. Correcting the mistaken case-14 source-identity statement using current authorization/CLI behavior.

This is a correction record, not a replacement for the reviewer. No second independent verdict is recorded here.

## 2. Source evidence and bounded findings

Source identity below is the Git blob SHA at canonical `main@e98660b32078ac163b7b74655651bc55ad8315d3`, the proposal's recorded base. These identities anchor the referenced behavior; they do not establish runtime or real-corpus facts.

| Subject | Source at recorded base | Verified boundary |
|---|---|---|
| Gate-0 split grouping | `src/gate0/split.py` — `0b4586b1617f53ac8e9137486b3a8f52fdf11a66` | `relation_components` groups supplied edges; its existence does not prove the edge set is complete or authenticated. |
| Authorized local declaration | `src/gate0/media_experiment.py` — `b3d7736462e5e6e5b3c36f676c4fa242e339dbec` | The declaration is a local metadata model. Validation reports missing Owner/rights/content/model/sandbox evidence; it is not itself a verified trust anchor. |
| Persisted gold consumer | `src/gate0/execution.py` — `535b73ae39977a0a1f472d40fe9c401263fec9fe`; `src/gate0/evaluation.py` — `bbf0b09945ef8a3282f1b10291305d69febba9e8` | Gold rows are loaded from the run artifact and supplied to evaluation. The reviewed path does not establish Gate-3 origin rejection. |
| Gold producer/schema | `src/gate0/labels.py` — `a19da676596645419a942501bf1a4a1888c86d72`; `schemas/gate0/gold_events.json` — `ee8d88ab68d3b3b5030bbd7bb4f25cb38831b848` | Gold construction/schema describe fields and shape; they do not by themselves authenticate judgment domain at consumer time. |
| Candidate identity lifecycle | `src/vip_fvs/pilot_authorization.py` — `88b034a1dc0da690fdc0d2b24f621ce4b561cba0`; `src/vip_fvs/cli.py` — `c1d0581734ba3bb58248739cd8b8a5524079b507` | Revision identity is optional in the type, but snapshot-lifecycle validation and the CLI prepare path reject missing identity before capture. The cross-Gate trusted binding remains unproven. |
| Direct preparation entry | `src/vip_fvs/real_source_service.py` — `d308be5a1b300986f0c429a6a38b43c32ad0e777` | `prepare_real_source` is callable separately and receives a request containing roots and runtime. It must be explicitly considered in a future admission grant. |

At this review, actual frozen Gate-0 evaluation/development membership artifacts with complete revision membership plus an independently verified Owner/rights trust anchor were **`NOT_OBSERVED`**. The local declaration model and correctly recomputed artifact digests do not close that evidence gap. Actual corpus equivalence under transforms and authenticated isolation of judgments were also **`NOT_OBSERVED`**. The proposal therefore remains fail-closed and `CONTRACT_BLOCKED`.

## 3. Six-cycle refinement ledger

| Cycle | Dimension | Result for the corrected proposal |
|---:|---|---|
| 1 | Authority and scope | **Pass:** every A-1…A-9 item remains a proposal; A-9 and any schema/source edits need separate Owner decision and exact grant. |
| 2 | Evidence and provenance | **Pass with explicit blocker:** source evidence is tied to the recorded base; complete frozen corpus sets and trusted anchor remain `NOT_OBSERVED`. |
| 3 | Technical correctness and refusal mapping | **Remediated:** reviewer omissions for direct service, persisted-gold consumer, and cases 2/3/6/10 are addressed in the proposal. Await independent re-review. |
| 4 | Integration and ownership | **Pass with future-grant condition:** all named hooks, direct service, writable roots, Gate-0 consumer/schema/tests, and writer boundaries are explicit; no implementation is authorized. |
| 5 | Safety and operational claims | **Pass:** no product tests were run for this proposal; historical 92-test receipt remains explicitly historical; no media/model/provider/Gate activity occurred. |
| 6 | Owner handoff and publication | **Pending:** final exact-head independent review and post-publication GitHub checks must be recorded before this proposal-review Goal can conclude. |

## 4. Nine Owner decisions

Every row remains `PROPOSED_NOT_ADOPTED`; choose `ACCEPT_AS_PROPOSED`, `REVISE`, `REJECT`, or `DEFER` separately. The recommendation column summarizes the proposal, not a decision already made.

| Item | Current proposal recommendation | Required Owner choice / condition |
|---|---|---|
| A-1 | `REVISE` — name pure verifier, every supported entry hook/test, bind all writable roots, reject protected-root aliases, and distinguish prebuilt-runtime limits. | Choose/revise exact hook and path grant; no implementation from this packet. |
| A-2 | `REJECT_AS_PROPOSED` — caller-built `MultiSourceManifest` is not authoritative corpus membership; use the chain described in D1. | Choose the authoritative frozen artifacts and whether this alternative replaces A-2. |
| A-3 | `REVISE` — bind real candidate identity and both corpus roles/label versions to accepted evidence. | Choose the identity/role fields and their trusted source. |
| A-4 | `ACCEPT_AS_PROPOSED` — fail closed if either baseline, provenance anchor, or completeness proof is absent. | Accept, revise, reject, or defer. |
| A-5 | `REVISE` — keep byte and declared-relation checks separate; transform equivalence is `NOT_OBSERVED`. | Choose any separately supported transformation evidence method or leave unobserved. |
| A-6 | `REJECT_AS_PROPOSED` — free-form `purpose` does not bind typed identity/provenance. | Choose a later typed authorization reference or separately authenticated referenced artifact; no auth schema edit now. |
| A-7 | `PROPOSED_NOT_ADOPTED` — exact frozen-run/inventory/split/membership/relation/label/policy chain and trusted anchor. | Name the accepted trust root, artifacts, completeness rule, and owner of each artifact. |
| A-8 | `PROPOSED_NOT_ADOPTED` — trusted complete relation coverage across both Gate-0 sets and candidate. | Name accepted relation source, provenance and coverage rule. |
| A-9 | `PROPOSED_NOT_ADOPTED` — reject Gate-3-origin judgment at Gate-0's persisted-gold consumer, subject to separate Gate-0 decision. | Decide consumer rule/provenance semantics and exact future grant for named source/schema/test paths. |

No choice above authorizes code. A later implementation Goal needs an adopted contract revision, a reviewed plan, exact exclusive path grants, and separate execution authorization. Until then, `G3.2.1 = CONTRACT_BLOCKED`.
