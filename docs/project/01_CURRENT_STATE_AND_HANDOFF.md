# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent post-run reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@106926a602665fe2746b970360fe81ce285378cf`  
**Current planning evidence:** `planning/superpowers-orchestration-v2@ede27e5134656dce19779520f05f13376e2d8149`  
**Latest reconciliation:** `docs/audits/2026-09-13-gate0-model-research-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified canonical repository evidence override this summary.

---

## 1. Current Project State

Gate-0 T00–T11 local/synthetic implementation remains:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 implementation maturity remains:

`M3_SYNTHETIC_READY`

Pilot 1 and its reproducibility continuation remain terminal:

`PILOT_1_COMPLETE`

Current orchestration disposition:

`KEEP_2_CONTROLLERS`

No three- or four-controller expansion is authorized or justified by current evidence.

The prepared real Gate-0 execution Goal remains:

`INACTIVE`

No protected-corpus processing, runtime/package installation, host/VM/container provisioning, model inference/smoke, provider/cloud inference, or scored Gate-0 run is authorized by current state.

---

## 2. Pilot-1 Certified Evidence

Certified Pilot-1 evidence remains:

- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`;
- `CONTINUATION_BASE_SHA = da0eaa57e453a953bfdc2353288b1f032f875ba6`;
- `CERTIFIED_CANDIDATE_SHA = a833667d4a541849bd4fad6be027281d21632bd3`;
- `CLOSEOUT_HEAD_SHA = f7dc1ad45a75f586aa940a8c7736c63664a4a4f6`;
- remote evidence head `origin/issue16/pilot1-concurrency-closure@c3e56e8741927798ca3cb2c255caaf854e3bad` is historical Issue #15 bookkeeping; Issue #16 remote durability is recorded separately in its reconciliation evidence;
- fresh Issue #16 recertifier A/B/C: PASS.

The Pilot result is orchestration evidence only. It does not establish retrieval quality, model feasibility, real-media behavior, or archive-scale performance.

---

## 3. Real Gate-0 Planning Artifacts

Prepared execution/readiness plan:

`docs/superpowers/plans/2026-09-13-gate0-real-diagnostic-activation-readiness.md`

Plan blob:

`0020d78f91cd50eac59acb33705453f848e86465`

Inactive Goal:

`docs/goals/issue-17-gate0-real-diagnostic-activation-goal.md`

Goal blob:

`3664fac54dfb792153fd273e9a7de736ace75db7`

Corrected prerequisite audit:

`docs/audits/2026-09-13-gate0-real-diagnostic-prerequisite-preflight-corrected.md`

Blob:

`df2a1a4a1026695fea7ec95002025e8969f7e8bb`

Host/model decision record:

`docs/decisions/2026-09-13-gate0-host-model-resolution.md`

Blob:

`148210abbf962c13383eec4a7928a54a1b9069ff`

Latest public-web model/host research:

`docs/research/gate0/2026-09-13-model-host-research.md`

Research blob:

`5d4fc9847ff1f8ce26ac52551277ba5bc11927d2`

Planning branch:

`planning/superpowers-orchestration-v2@ede27e5134656dce19779520f05f13376e2d8149`

---

## 4. Current Prerequisite State

The former implementation-missing blocker was an authority error and remains removed. Canonical `main` contains the Gate-0 executable synthetic runtime, CLI, launcher attestation, stages, temporal/extraction logic, schemas, fixtures/tests, verifier, and implementation receipt.

Therefore:

- canonical T00–T11 executable synthetic runtime: `READY`;
- CLI/schema/13-artifact/verifier surface: `READY`;
- synthetic temporal/extraction logic: `READY`;
- real host/model/media/resource observations: not established by synthetic evidence.

### Host / sandbox

`BLOCKED_PREREQUISITE`

The observed planning host is macOS/arm64. The frozen real Gate-0 boundary requires an eligible Linux environment exposing literal `/usr/bin/bwrap`, literal `/usr/bin/python3.11` reporting Python 3.11.9, the exact bwrap argv/mount/clearenv/network-deny contract, child sentinel, and decoder/runtime resolution inside the sandbox.

CPU-only Linux x86_64 is currently the preferred first-smoke host class in principle. No host has been provisioned or measured, and performance remains `NOT_OBSERVED`.

### Semantic model/runtime

Model-selection uncertainty has been narrowed by authorized public-web research.

Research verdict:

`PREFERRED_CANDIDATE_SIGLIP_BASE_PENDING_ACQUISITION_AUDIT`

Preferred candidate:

`google/siglip-base-patch16-224`

The research record identifies this as the strongest current fit for the frozen single local image-text semantic arm, with Apache-2.0 model declaration, official Transformers loading path, explicit processor artifacts, 224×224 input, a 768-dimensional shared representation configuration, and an 813 MB safetensors artifact in an approximately 1.63 GB repository snapshot.

This is a selection result only. It does **not** establish local availability or executable feasibility.

Still unresolved until acquisition/runtime/smoke evidence exists:

- exact immutable Hugging Face revision;
- complete acquired file manifest;
- local SHA-256 digests for all acquired artifacts;
- weights/code/processor/tokenizer license and notice boundaries;
- exact Python 3.11.9-compatible dependency lock and wheel hashes;
- complete local runtime;
- resource footprint and CPU throughput;
- literal sandbox/no-egress behavior with the selected runtime;
- deterministic media-free smoke;
- retrieval quality.

Current overall prerequisite verdict remains:

`GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL`

---

## 5. Model Research Reconciliation

Independent reconciliation verified the planning record at:

`planning/superpowers-orchestration-v2@ede27e5134656dce19779520f05f13376e2d8149`

and research blob:

`5d4fc9847ff1f8ce26ac52551277ba5bc11927d2`.

Primary public sources corroborate the material selection facts, including the official Hugging Face Apache-2.0 label, model/processor configuration, 813 MB safetensors artifact, and documented offline-loading controls. These facts support a later acquisition audit; they do not silently upgrade model feasibility.

Detailed reconciliation:

`docs/audits/2026-09-13-gate0-model-research-reconciliation.md`

The dependency-safe sequence is now:

1. **model acquisition only** for the selected SigLIP family/revision, including immutable provenance/license evidence;
2. separately authorize runtime/package installation and lock creation;
3. identify/provision or authorize an eligible Linux execution environment informed by the acquired model/runtime envelope;
4. separately authorize a media-free sandbox/model smoke;
5. only after smoke feasibility, collect/freeze protected-corpus, policy, query, split, labeler, and adjudication inputs;
6. consider explicit Issue #17 activation only after every prerequisite is READY.

Do not combine these authorization stages silently.

---

## 6. Immediate Next Action

Do **not** activate Issue #17.

Do **not** install runtime packages.

Do **not** provision a host/VM/container.

Do **not** run inference or a smoke.

The smallest useful next authorization is:

> **Model acquisition only:** acquire the official `google/siglip-base-patch16-224` repository at one explicitly selected immutable revision and preserve a complete acquisition/provenance/license evidence bundle. This authorization may permit only the network transfer required for those named official model artifacts. It does not authorize runtime installation, host provisioning, inference, protected-media access, provider/cloud inference, or Gate-0 execution.

The acquisition step must freeze the exact revision before transfer, preserve the official source URL and publisher identity, acquire only an explicit allowlist of required model/config/processor/tokenizer/license/notice artifacts, compute local SHA-256 digests, and distinguish acquired model evidence from later runtime dependency evidence.

If acquisition reveals a license/provenance contradiction, unexpected remote-code dependency, or materially different artifact set, stop before installation and return a blocked disposition.

---

## 7. User-Dependent Experiment Inputs Deferred

Still required before Issue #17 activation:

- owner-approved already-local corpus identity/root;
- distinct discovery and processing authorization/policy, retention, expiry/revocation, and zero-egress boundary;
- source/session/revision/copy-relation inventory and split feasibility;
- two independent labelers and adjudicator;
- frozen 24-positive + 8-plausible-absent evaluation queries;
- eight separate development queries;
- later source-native probing of authorized media.

These remain intentionally deferred until host/model smoke feasibility is established.

---

## 8. Current Authorization Boundary

Current state does **not** itself authorize:

- protected/archive media inspection or processing;
- corpus-root filesystem discovery;
- runtime/package/tool installation;
- host/VM/container provisioning;
- model inference or media-free smoke;
- provider/cloud inference;
- scored Gate-0 execution;
- Gate 1–3 execution;
- editing/render/export;
- production promotion;
- destructive cleanup;
- topology expansion;
- weakening/reinterpreting the frozen Linux sandbox contract.

A separately explicit model-acquisition authorization may permit bounded external transfer only for the selected official SigLIP artifact bundle and acquisition evidence. It must not broaden any other boundary.

Issue #17 remains inactive.

---

## 9. Important `NOT_OBSERVED` Facts

Still `NOT_OBSERVED` or unestablished:

- actual eligible Linux bwrap/Python child-boundary execution;
- actual network-deny behavior on an eligible host;
- selected model locally installed/executable;
- dependency closure under Python 3.11.9;
- media-free model smoke;
- real decoder/PTS behavior on authorized media;
- real artifact production/report closure;
- real indexing/query latency and resource use;
- real Gate-0 retrieval outcome;
- archive-scale performance;
- production behavior.

Do not infer these from public research or synthetic implementation.

---

## 10. Fresh-Session Rule

A fresh agent should:

1. read `AGENTS.md`;
2. read `docs/INDEX.md`;
3. read `docs/project/00_PROJECT_CHARTER.md`;
4. read this file;
5. read `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. read `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. read `docs/audits/2026-09-13-post-issue16-pilot1-reconciliation.md`;
8. read `docs/audits/2026-09-13-gate0-preflight-authority-reconciliation.md`;
9. read `docs/audits/2026-09-13-gate0-real-diagnostic-prerequisite-preflight-corrected.md`;
10. read `docs/decisions/2026-09-13-gate0-host-model-resolution.md`;
11. read `docs/audits/2026-09-13-gate0-host-model-decision-reconciliation.md`;
12. read `docs/research/gate0/2026-09-13-model-host-research.md`;
13. read `docs/audits/2026-09-13-gate0-model-research-reconciliation.md`;
14. read the frozen Gate-0 experiment contract and prepared Issue #17 plan/Goal when relevant;
15. verify mutable/current facts against canonical GitHub state before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
