# Convergence-cost challenge

**Lane:** `CHALLENGE-CONVERGENCE-COST`  
**Base:** `4d0b01b075a47cb3b012b3af6a91d1ae3ac3961e`  
**Scope:** Falsify optimistic LOW/MEDIUM/HIGH convergence ratings and proposed ordering using the frozen survey evidence. This is an adversarial planning memo, not an integration disposition. No candidate refs were changed or tested.

## Finding

Any single ordinal convergence estimate is under-specified unless it names the unit (pair, family, or final union), accepted target head, and whether cost includes identity/authority reconciliation and evidence revalidation. The survey's own path-overlap note says many overlaps are only preliminary signals, while lineage says several refs are diverged siblings. Conversely, zero shared paths is insufficient to call a pair independent when one consumes the other's API, source identity, authority, or evidence semantics. Treat estimates as provisional until exact candidate heads and their handoffs are frozen.

A useful cost definition is **reconciliation work to a tested, authority-valid candidate**, excluding ordinary implementation of missing product capabilities. Under this definition, cost is driven by (1) exact-head/lineage selection, (2) textual and semantic overlap, (3) contract/schema/API normalization, (4) provenance and evidence compatibility, and (5) verification reruns. Counting changed paths or commits alone misses most of these dimensions.

## Ratings that appear understated or unsupported

| Pair / family | Minimum planning rating | Why | What could lower it |
|---|---|---|---|
| Root-I R1–R4 repairs ↔ Root-O authority-boundary candidate | **HIGH** for combined candidate | All four repair path sets intersect Root-O's accumulated changed tree (13 product paths total, 39 shared product paths overall). R1 shares CLI/preflight/attestation call paths; R3 shares manifest/ledger schemas and verifier; R4 shares temporal modules/tests but concerns different semantics. Root-O tip lacks its own handoff/verification receipt, so these are not just patch conflict resolution: exact change attribution and verification must be rebuilt. | Function-level comparison could isolate some independent hunks; Root-O's three tip-only test files do not bound its accumulated semantic changes. Keep each repair separate until the exact authority-bearing path is reconciled. |
| Root-O / VIP-FVS-012 ↔ Root-M editorial/render/QC | **HIGH** | 45 product-path overlaps (Root-O↔Root-M) and 9 editorial overlap paths, including human-decision schema, editorial plan/decision, Gate-3 functional prototype and render adapter. These touch authority, admission, plan revision, render receipts and QC semantics. Root-O state is a repair candidate without terminal evidence; Root-M is an ancestor of Root-N, making candidate choice and downstream verification consequential. | May be reduced by choosing a single terminal candidate as source of truth and treating the other as comparison evidence, rather than unioning both. |
| Root-K semantic/multisource ↔ persistent-index/semantic-core candidate(s) | **HIGH** where more than one sibling candidate is combined | Exact shared storage/index/search/local-semantic/retrieval surfaces and tests; Root-K explicitly extends persistence with per-location revision provenance, multi-source policy checks, resume/failure accounting and retrieval provenance. Semantic branch and Root-K diverge; Root-K code terminal differs from durable handoff head. Persistent historical candidate is not a current accepted ref. Matching API signatures do not resolve SQLite migration, revision/path identity, resume restamping, or error-accounting behavior. | Prefer Root-K's exact code terminal as one candidate and use historical semantic/persistent artifacts as evidence, not as whole-branch merge inputs. Still requires downstream API and schema verification. |
| Gate-0 recovery ↔ persistent-index historical candidate | **LOW only for feature-level integration; MEDIUM for branch-level merge** | The 90 shared product paths appear to be accumulated Gate-0 history, not a dependency of the persistent-index feature. A raw branch merge would nevertheless carry broad overlapping files and historical changes. | Extract / compare only the relevant persistent-index commits or use the current mainline baseline; confirm exact ancestry and avoid unioning broad accumulated trees. |
| Root-K ↔ Root-L | **LOW textual merge cost, MEDIUM semantic verification cost** | K is ancestor of L, so no sibling code union is required. But L's reliability layer consumes K contracts and fixes/xfails/problem routing must be reevaluated against the exact chosen K subject. K's DEF-8/9 and strict xfails persist as explicit constraints. | If exact L head contains the chosen K code and handoff/test provenance binds it, treat as a single candidate lineage and verify only downstream deltas. |
| Root-M ↔ Root-N | **LOW textual merge cost, MEDIUM evidence/provenance cost** | M is ancestor of N, so this is one lineage, not two independent products to merge. Root-N's 160-commit distance and inherited editorial surfaces make evidence attribution and exact tested-head binding important. | Use N's exact terminal handoff and identify code terminal separately from bookkeeping commits before verification. |
| Root-N ↔ Root-O variants | **HIGH / order unresolved** | N and O cold-closer are diverged siblings; O has multiple later sibling remediation refs. O changes overlap N/M editorial, render and source-authority paths. The O variant selection is itself unresolved; no candidate may be chosen by branch title or newest SHA alone. | Resolve O's applicable exact terminal/handoff and shared-surface deltas first. If no actual desired union exists, keep independent candidates rather than forcing a merge. |
| Root-I ↔ Root-J | **LOW code overlap, MEDIUM portfolio-level evidence cost** | No shared product paths are reported and lineage shows independent heads, so likely independent implementation. But distinct gates have separate authorization, receipts, schemas and test provenance; no order follows from branch chronology. | Keep gate-specific candidates and receipts separate; combine only at a portfolio manifest layer if contracts explicitly permit. |

These ratings are floors for planning, not estimates of person-hours. The evidence does not support a numeric duration estimate.

## Pairwise independence: safe versus only apparently safe

**Safely parallel at code level, subject to exact-head confirmation:** R1, R2, R3, R4 each have disjoint declared paths from one another. Root-I and Root-J have no reported shared product paths and are ancestry-independent. Gate-specific review of their own receipts can proceed in parallel. This does not imply their evidence or authority may be pooled.

**Not safe to treat as independent writers:** Root-K and semantic-core share 11 product paths; K and multisource share 15; semantic-core and multisource share 11. Their lower-level source-location revision and retrieval API contracts are coupled even where a worker owns different files. Gate-0 recovery and persistent-index have a misleadingly large inherited path intersection (90), so branch-level work must be separated from feature-level work. Root-O intersects most families because its tree contains broad accumulated changes; path intersection alone does not prove every pair conflicts, but it defeats an unqualified LOW rating until hunks and consumers are checked.

**Evidence-safe independence:** independent teams may inspect separate candidate receipts concurrently. Their results must remain bound to exact tested heads and distinct evidence claims; a pass on one snapshot cannot certify a later combined tree. Source identity, policy decision, run/attempt, artifact provenance, and evidence-state bindings are shared semantics even when source files do not overlap.

## Challenge to proposed ordering

A total order is not justified by the evidence. The only explicit ancestry constraints here are K→L and M→N. Preserve those as lineage, not as a reason to merge K/L or M/N twice. Do not infer I→J, J→K, L→M, N→O, or an O-variant ordering. The path-overlap memo explicitly leaves candidate-level Root-I/Root-O dependency `NOT_ESTABLISHED`; the ancestry census reports several sibling pairs with neither-direction ancestry.

A safer partial-order plan is:

1. **Freeze identities and dispositions first:** select exact code terminal versus bookkeeping/handoff head per candidate; determine which refs are active candidates, historical comparison sources, or superseded artifacts. Root-O requires particular care: its selected 13e42a16 candidate has no local durable handoff/test record at that tip; earlier blockers apply to earlier subjects and cannot be declared closed from the repair commits.
2. **Reconcile shared contracts before scheduling dependent implementation:** Gate-0 authorization/identity and temporal enums; Root-K source-revision/path semantics and index persistence; VIP-FVS/editorial authority and render/QC receipts. Resolve or explicitly preserve open Problems, especially DEF-8/9 and Root-O authority/timestamp blockers.
3. **Keep disjoint gate work parallel:** R1–R4 and Gate-1 work can progress independently where exact owned paths/contracts remain disjoint. Gate-0 recovery work should not be conflated with persistent-index merely because broad history overlaps.
4. **Bind dependent verification to the exact accepted union:** rerun focused suites on the integrated candidate, then relevant regression suites; carry skips, xfails, unavailable runtime checks and absent handoffs as `NOT_OBSERVED` or open Problems. A green ancestor's result does not flow forward automatically.

This is a dependency-aware partial order, not an integration authorization. The applicable owner/gate authority still constrains which unions or executions are allowed.

## Uncertainty ledger

| Cost dimension | Survey evidence | Remaining uncertainty / consequence |
|---|---|---|
| Path | Mechanical shared-path counts; Root-O broad accumulated tree | No hunk-level attribution in several pairs. High overlap can overstate feature conflict; zero overlap can understate consumer coupling. |
| API/schema | Shared API modules, Gate-0 schemas/verifier, editor/render schemas identified | Exact signature/schema compatibility is not established across every candidate tip. Require version and required-field comparison. |
| Temporal | Root-I R4 identifier conformance and Root-O timestamp parsing are distinct issues; semantic seconds and measured source PTS are separate | Same module overlap must not collapse typed time domains. Confirm no timestamp promotion or alias/fallback regression. |
| Evidence | Test counts are tied to several exact subjects; some candidates lack terminal handoffs | Combined candidate needs its own verification record; inherited tests cannot establish current result. |
| Source identity | Root-K carries per-location revision and digest; Gate-0 policy binds ordered revision scope; Root-G/K bridge absent | Do not invent bridge or widen identity syntax. Directory/multi-source mapping remains a contract edge. |
| Authority | Root-O direct API bypass was load-bearing on 79770e70; later repair tip lacks own receipt | Edits/tests listed in history do not establish closure. Require exact-head authorization-boundary verification and applicable recertification. |
| Provenance | Root-K handoff binds exact code SHA/interface digest; multiple reports separate code terminal from bookkeeping head | Preserve exact candidate/tested SHA, source revision, run/attempt and artifact lineage through any union. |
| Tests/runtime | Root-K reports 912 passed, 10 skipped, 12 xfailed; Torch cases unavailable; OS egress denial not observed. Other lane results are historical subject-bound. | Treat these as reported evidence, not rerun. Verify new head; don't promote synthetic/local evidence to archive or hermeticity claims. |
| Ref/acceptance | Branches exist and ancestry was tested; liveness/acceptance not established | No ranking by branch title, recency or ref existence. Exact owner disposition may change the candidate set and cost materially. |

## Handoff

- `STATUS`: COMPLETE (challenge memo only)
- `BASE_SHA`: `4d0b01b075a47cb3b012b3af6a91d1ae3ac3961e`
- `CHANGED_PATHS`: `.orchestration/surveys/current-candidate-convergence-v1/challenges/convergence-cost.md`
- `PUBLIC_INTERFACES_CHANGED`: none
- `SHARED_SURFACES_TOUCHED`: none
- `TEST_ENTRYPOINTS`: none; read-only challenge
- `OPEN_PROBLEM_IDS`: none created; referenced unresolved items remain as cited
- `BLOCKER`: none
- `STATE_PATH`: this memo
