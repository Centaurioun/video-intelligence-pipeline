# Video Intelligence Pipeline — Product Definition and UX Direction

**Date:** 2026-11-04  
**Status:** PROPOSAL FOR OWNER REVIEW  
**Scope:** the uploaded Impeccable `PRODUCT.md`, not a change to canonical repository code  
**Reference:** canonical `Centaurioun/video-intelligence-pipeline` `main@592952daf475b1bbae2eebdee64d992c1a744f08` (observed during preparation); LAB main observed separately; live repo must be re-checked at integration time.

## 1. What is being designed

Create a precise `PRODUCT.md` suitable for Impeccable/Codex product and interface critique. It should define the **real product's long-term purpose**, classify the future UI as **unapproved**, and make evidence/authority boundaries visible to downstream design tools. It should not invent present UI features, users, measurements, or permissions.

## 2. Superpowers brainstorming: alternatives and choice

**Approach A — polish the existing file only.** Minimal disruption, but `Platform: web` can be read as a commitment and the initial document leaves proposed roles, first use case, and design guardrails insufficiently distinguished from established product facts. Not selected.

**Approach B — author a full web product PRD and high-fidelity UI now.** Tangible, but prematurely selects delivery architecture and could misrepresent Gate-0 custom UI restrictions or imply real authority. Rejected pending owner architecture/design approval; reconsider once real user, mode, and permissions are decided.

**Approach C — project-truth `PRODUCT.md` with an explicitly provisional first UI use case and a separate editable concept diagram.** Selected for this draft because it serves the Impeccable agent, preserves governing source contracts, and leaves UI scope reversible. This is a recommended approach; **owner selection/approval has not yet been recorded**.

## 3. Defining the design boundary

**Established mission:** local-first, selectively hybrid useful-moment discovery and evidence-preserving editorial handoff for performing-arts footage.  
**Working user hypothesis:** editorial researcher (primary for first concept), human editor, archive operator, QC reviewer (secondary). No validated user study.  
**Proposed first screen:** Candidate Review & Evidence Workspace; not a frontend implementation commitment.  
**Primary UX success hypothesis:** an editor can interpret retrieval evidence, its limitations, and the next safe review action, without treating a candidate timestamp as an exact cut.  
**Non-goals:** full NLE, auto reel generator, production exports, full archive indexing, new UI subsystem, provider-specific production workflows.

## 4. Six-cycle iterative refinement ledger

### Cycle 1 — source-evidence inventory

**Input:** uploaded PRODUCT.md; canonical charter, current handoff, orchestration design, maintenance protocol, canonical contracts, Gate-0 experiment contract, four-Gate WBS; current main SHA.  
**Finding:** underlying mission and source/temporal invariants are correct, while `web` is an interface hypothesis.  
**Refinement:** preserve original mission and canonical evidence classes; add platform interpretation and authority disclaimer.

### Cycle 2 — user-role and job-to-be-done stress test

**Finding:** 'editors and researchers' is a domain hypothesis, not validated primary-user research. A UI for archive custodians has a different first task from one for assistant editors.  
**Refinement:** distinguish editorial researcher, human editor, custodian, and QC operator; mark all role assignments as unconfirmed; describe one candidate-review task instead of a feature catalog.

### Cycle 3 — gate and scope adversarial check

**Finding:** an interface can accidentally imply a completed Gate-0 experiment, authentic source work, or an approved new UI even while claiming to be a prototype.  
**Refinement:** label all screens 'future design hypotheses'; disallow UI-as-policy authority; explicitly distinguish Gate-0's one semantic arm from Gate-1's wider capability comparisons and forbid real-operation claims.

### Cycle 4 — temporal and evidentiary UX failure testing

**Finding:** accurate-looking timecodes, drag handles, green statuses, and auto-approval CTAs could visually upgrade a semantic candidate into measured source PTS or authentic human approval.  
**Refinement:** put 'candidate', 'not measured', 'review needed', 'refused' and 'human decision' into separate UX states; surface source occurrence/revision and relevant evidence next to actions; prohibit seconds × nominal FPS for VFR.

### Cycle 5 — Impeccable design-context suitability

**Finding:** a general engineering charter alone gives a design tool too little guidance on first-screen focus, interaction hierarchy, accessibility, and aesthetic clichés; prescribing colors or a fake product brand would be arbitrary.  
**Refinement:** keep `<!-- impeccable:product-schema 1 -->` and the original expected headings, add future screen, accessibility, and non-goal sections; specify design quality constraints without inventing a visual brand or committed tech stack.

### Cycle 6 — review and acceptance gates

**Finding:** the resulting file must remain explicitly provisional, and generated artifacts must be checkable without making stronger claims than their sources.  
**Refinement:** add an open-decision list and owner's approval boundary; require a future user-validation and architecture decision before product UI implementation. Verify five canonical evidence class spellings and `NOT_OBSERVED` distinction, versioned source provenance, no automation/production claims, and preservation of Impeccable's product schema marker.

## 5. Proposed design acceptance criteria

- Product purpose and eventual workflow match the verified charter.
- `Platform: web` is explicitly *a proposed UI surface*, not a software deployment claim.
- User roles are marked as hypotheses; no fabricated users, metrics, interviews, or market claims.
- Semantic retrieval candidates never acquire exact-source edit authority through visual presentation.
- Native PTS/timebase, human judgment, QC, and policy decisions remain separate.
- A blocked action can explain its prerequisites without overriding them.
- Actual Gate-0 experiment is not confused with Gate-1 multi-profile studies.
- Synthetic tests, GitHub CI, real measured evidence, and approval are distinct.
- The earliest design artifact is exploratory, editable, and not production code.

## 6. Rejected features and reconsideration triggers

| Rejected for now | Reason | Reconsider when |
|---|---|---|
| Full autonomous video-editing dashboard | Premature and undermines human authority | Gate-3 and Owner-approved human workflow warrant it |
| Automatic duplicate deletion/canonicalization | Identical bytes do not authorize source mutation | Separately adopted custody and preservation policy permits it |
| Green 'ready to export' from synthetic receipts | Evidence laundering | Genuine source refinement, human decision and QC/authorization exist |
| Mandatory web frontend technology choice | Not an adopted subsystem | Owner chooses UI platform and validates first user task |
| Full-archive vector explorer | Gate-2 scale unjustified | Actual diagnostic/evaluation and workload evidence justify expansion |
| Model/provider marketing dashboard | Provider choice still a Gate-1 question | Authentic benchmark + separate authorization exist |

## 7. What remains for owner approval

1. Approve or revise Approach C as the versioned product-design starting point.
2. Identify the first actual user and their highest-value task.
3. Decide whether the future visual surface is local web, native desktop, NLE integration, or no UI yet.
4. Approve a scoped UX design brief before implementation planning or code changes.

**No canonical or LAB repo writes, real media operations, or Gate promotions are authorized by this draft.**
