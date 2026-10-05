# Lane B — License scope decomposition

**Run:** `run-20261005-h3-b05-source-trust-license-design`

**Task:** `H3-B05-PUBLIC-MODEL-SOURCE-TRUST-AND-LICENSE-EVIDENCE-DESIGN`

**Base:** `46261c365a024cfe487cf64df3f0345f142f4710`

**Scope:** Read-only review of repository evidence and intended-use scoping. No legal research, network access, artifact access, model execution, benchmark, or admission decision.

## Existing frozen rule

The current model-selection spec §3.1 requires exact-revision license/use evidence, including source/date, author or publisher, license identifier and text digest, covered artifact files, retention/redistribution/use restrictions, and unresolved terms. It says a badge, permissive code license, organization name, or missing restriction is not clearance; ambiguous evidence is `LICENSE_USE_UNRESOLVED` and blocks admission/execution. It also states the project records evidence and disposition, not a legal opinion (`docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md:40`). The preflight blocks execution if license/use evidence is incomplete (`:43`), while the benchmark's non-claims explicitly say it does not establish training-data rights (`:149`).

This wording correctly prevents a model-card tag from being treated as complete clearance, but it does not operationally distinguish evidence completeness from whether every related rights question must be resolved for the narrow local synthetic benchmark use. That ambiguity can make training-data terms and downstream redistribution questions act as implicit benchmark blockers.

## Evidence decomposition by rights-bearing component

| Component | Local synthetic benchmark execution only | Production deployment | Redistribution / commercial distribution |
|---|---|---|---|
| **Model artifact / weights** | Record exact artifact/revision, applicable license text or controlling terms, coverage, and known use restrictions. Require an owner disposition that the evidence is sufficient for this exact local evaluation scope. A repository/model-card license label alone is a lead, not dispositive evidence. | Reassess exact deployment mode, users, geography, commercial status, and restrictions; require owner disposition for deployment. This design cannot infer permission from a local benchmark disposition. | Reassess rights to convey the weights and attached notices/conditions; a local-use disposition does not grant redistribution. Commercial distribution needs an explicit scoped disposition. |
| **Repository / model-card metadata** | Retain as provenance and discovery evidence, with immutable revision and digest where available. It describes assertions and scope; it is not automatically the governing license or proof that all artifacts share its terms. | Preserve and revalidate against the exact deployed revision and artifacts; resolve conflicts with license text or other authoritative terms. | Retain with distributed package records if relevant; metadata alone does not authorize onward distribution. |
| **Upstream implementation / code** | If only independently installed runtime code is used, identify its exact package/version and license evidence in the runtime inventory. If upstream code is copied or modified into the benchmark, assess that code separately. | Inventory actual shipped or hosted software and transitive code; obtain owner disposition for this deployment scope. | Assess licenses/notices for every included/copied component and required source/notice obligations for the distribution form. |
| **Tokenizer assets** | Treat tokenizer vocabulary/model/config assets as separately identifiable artifacts; record asset-level source, revision, hashes, and license/terms evidence if distinct from weights. Require evidence adequate for local loading/use, with unknown separate terms visible. | Reassess assets actually deployed, including service exposure and any distribution to nodes/clients. | Explicitly assess conveyance rights and notices for tokenizer files separately where terms differ or coverage is uncertain. |
| **Training-data provenance / terms** | Record what is actually disclosed and mark gaps `NOT_OBSERVED`; do not make unreported training-data rights an automatic local synthetic benchmark blocker unless governing policy expressly requires that. Existing benchmark spec says the benchmark does not establish training-data rights (`docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md:149`). Any known use restriction still needs owner disposition. | Record disclosed provenance and known restrictions; escalate unresolved restrictions to owner/legal review when they bear on intended deployment. This lane does not decide the legal effect of training-data provenance. | Record provenance/terms and require separate explicit owner/legal disposition for the distribution/commercial scope; local execution evidence does not settle these matters. |
| **Runtime dependencies** | Inventory the actual runtime/package versions and their applicable licenses; identify whether dependencies are merely present/executed or copied into the benchmark environment/package. Preserve their notices. Resolve known use restrictions before execution; do not infer their terms from the model license. | Inventory direct and transitive deployed dependencies, service/container contents, notices, and applicable restrictions; separate software compliance from model artifact clearance. | Inventory all bundled/transitive components and fulfill the distribution-specific notice/source/other conditions as applicable; obtain explicit scoped disposition. |

The table is a **policy-evidence framework**, not a statement that a particular license grants or denies any use. Categories and dispositions must be tied to what the project actually does (local load, code copying, deployment, or transfer).

## 224 historical case study (no new disposition)

Existing evidence identifies `google/siglip-base-patch16-224` at revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; the local model-card digest supplied for this task is `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3`, and the retained Big Vision license digest is `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`. Historical acquisition records identity, local-byte provenance, processor/tokenizer/config assets, and acquisition-time license evidence only (`docs/audits/2026-09-13-gate0-model-acquisition-reconciliation.md:30-44`).

The current dossier characterizes the model-card Apache-2.0 declaration and retained Google Big Vision Apache-2.0 text as `LICENSE_AUDIT_CONDITIONAL`; it expressly says runtime dependency licenses, training-data/acceptable-use terms, and a fresh read of license bytes were not certified (`docs/agent-runs/run-20261005-h3-b05-model-selection-dossier/decision-dossier.md:42`; `candidate-matrix.json:92-99`). These are useful category-specific evidence, not a basis for either upgrading or downgrading the frozen admission status. No new admission decision is made here.

## Proposed scope rule for the design owner

1. Make license evidence and use disposition **scope-indexed**: `LOCAL_SYNTHETIC_BENCHMARK`, `PRODUCTION_DEPLOYMENT`, and `REDISTRIBUTION` (with commercial status captured where relevant).
2. For local synthetic execution, require an exact-revision evidence packet for the model artifact and any separately licensed tokenizer assets, plus an inventory/disposition for runtime dependencies actually used. Preserve model-card metadata as corroboration, not clearance. Resolve known restrictions and conflicts; label unknowns rather than treating silence as permission.
3. Record training-data provenance/terms when disclosed and applicable, but do not automatically block local synthetic execution solely because training-data rights are undisclosed. A narrower explicit governing policy can impose a stronger rule.
4. Never carry a local-benchmark disposition forward as production or redistribution authority. Require a new scoped evidence review and owner disposition for either.
5. The project records evidence, uncertainty, and owner disposition; it does not provide legal advice. Where legal interpretation is required, record `OWNER/LEGAL_REVIEW_REQUIRED` rather than making a legal conclusion in the engineering record.

## Evidence limits and open items

- No license text was re-opened or checked against bytes in this lane; reliance is on the cited historical dossier and audit summaries.
- Exact runtime dependency set and its licenses are `NOT_OBSERVED` in the cited 224 evidence.
- No claim is made about legal sufficiency, license interpretation, training-data rights, production permission, commercial permission, or redistribution permission.
- Owner decision required: whether this scope-indexed evidence rule is adopted and which evidence classes are hard prerequisites for each use scope.
