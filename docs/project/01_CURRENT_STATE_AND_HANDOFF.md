# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent post-run reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@4736b2e7ef3fa4646acc4ccfe3f767a0cc823359`  
**Current planning evidence:** `planning/superpowers-orchestration-v2@283b003daf6c2e27931d4f957791f104026fa105`  
**Latest reconciliation:** `docs/audits/2026-09-13-gate0-host-model-decision-reconciliation.md`  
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

No real/protected corpus processing, model acquisition/install, provider/cloud execution, or scored Gate-0 diagnostic run is authorized.

---

## 2. Pilot-1 Certified Evidence

Certified Pilot-1 continuation evidence remains:

- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`;
- `CONTINUATION_BASE_SHA = da0eaa57e453a953bfdc2353288b1f032f875ba6`;
- `CERTIFIED_CANDIDATE_SHA = a833667d4a541849bd4fad6be027281d21632bd3`;
- `CLOSEOUT_HEAD_SHA = f7dc1ad45a75f586aa940a8c7736c63664a4a4f6`;
- remote evidence/bookkeeping head `origin/issue16/pilot1-concurrency-closure@c3e56e8741927798ca3cbf00d18a68f81ba71930`;
- fresh recertifier A/B/C: PASS.

The certified fixture establishes bounded two-controller orchestration evidence only. It is not retrieval-quality, model-feasibility, or real-media evidence.

---

## 3. Real Gate-0 Planning Artifacts

Prepared planning artifacts remain unchanged and inactive:

Plan:

`docs/superpowers/plans/2026-09-13-gate0-real-diagnostic-activation-readiness.md`

Plan blob:

`0020d78f91cd50eac59acb33705453f848e86465`

Inactive Goal:

`docs/goals/issue-17-gate0-real-diagnostic-activation-goal.md`

Goal blob:

`3664fac54dfb792153fd273e9a7de736ace75db7`

Corrected prerequisite audit:

`docs/audits/2026-09-13-gate0-real-diagnostic-prerequisite-preflight-corrected.md`

Audit blob:

`df2a1a4a1026695fea7ec95002025e8969f7e8bb`

Current host/model decision record:

`docs/decisions/2026-09-13-gate0-host-model-resolution.md`

Decision blob:

`148210abbf962c13383eec4a7928a54a1b9069ff`

Current planning branch:

`planning/superpowers-orchestration-v2@283b003daf6c2e27931d4f957791f104026fa105`

---

## 4. Corrected Prerequisite State

The historical preflight's implementation-missing conclusion was an authority error and is not current state.

Canonical `main` contains the Gate-0 executable synthetic runtime, including:

- `scripts/gate0-run.sh`;
- `src/gate0/cli.py`;
- launcher attestation and Gate-0 stage modules;
- temporal/extraction logic;
- schemas, fixtures, tests, and verifier;
- `docs/gate0/implementation-receipt.md`.

Therefore:

- canonical T00–T11 executable synthetic runtime: `READY`;
- CLI/schema/13-artifact/verifier surface: `READY`;
- synthetic temporal/extraction logic: `READY`;
- real execution/model/media/resource evidence: not established by those synthetic results.

Current valid technical blockers are:

### Host / sandbox

`BLOCKED_PREREQUISITE`

The observed planning host is macOS/arm64 and does not provide the frozen literal Gate-0 execution boundary, including `/usr/bin/bwrap`, `/usr/bin/python3.11`, and the required Linux child/network-namespace behavior.

### Semantic model/runtime

`BLOCKED_PREREQUISITE`

Canonical config remains placeholder-bound for the real semantic arm: model identity, weights/processor provenance, representation space/dimension, license, complete runtime, and smoke feasibility are not established.

Current overall prerequisite verdict:

`GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL`

---

## 5. Host/Model Decision

Current repository evidence does not support choosing a concrete semantic model or provisioning a final host independently.

The host and model prerequisites are coupled because a concrete model determines framework/runtime packages, weight footprint, processor/dimension, CPU-vs-accelerator feasibility, and practical resource requirements, while the frozen Gate-0 protocol independently requires the literal local Linux/bwrap/Python boundary.

The dependency-safe sequence is:

1. **public-web/model-license research only** for candidate offline local text-to-image embedding models and host/runtime compatibility;
2. select a model and compatible host class together;
3. separately authorize model acquisition/download if required;
4. separately authorize runtime/package installation and lock creation;
5. separately authorize media-free sandbox/model smoke execution;
6. only after smoke feasibility is established, collect/freeze protected-corpus, policy, query, split, labeler, and adjudication inputs and consider Issue #17 activation.

Do not combine these authorization stages silently.

An already-existing local Linux VM is protocol-compatible in principle only if the guest itself satisfies all literal path, bwrap, Python, mount, clearenv, network-denial, child-sentinel, decoder, and eventual model/runtime requirements. Its performance and capacity remain `NOT_OBSERVED` until measured.

---

## 6. Immediate Next Action

Do **not** activate Issue #17.

Do **not** provision a VM/host yet.

Do **not** download a model or install runtime packages yet.

The smallest useful next authorization is:

> **Research-only authorization:** public-web/model-license and compatibility comparison for offline local text-to-image embedding candidates. No model download, package installation, host/VM/container provisioning, protected-media access, provider/cloud inference, or model execution.

The research task should identify a defensible shortlist of concrete candidate model/revision/license/runtime combinations and assess each against the frozen Gate-0 host/model acceptance envelope. It should also state which host class can support each candidate without treating performance as observed.

Only after this research is independently reconciled should the user choose a candidate model/host envelope and decide whether to authorize acquisition, installation, or a media-free smoke.

---

## 7. User-Dependent Experiment Inputs Deferred Until Host/Model Viability

Still required before any Issue #17 activation:

- owner-approved already-local corpus identity/root;
- distinct discovery and processing authorization/policy, retention, expiry/revocation, and zero-egress boundary;
- source/session/revision/copy-relation inventory and split feasibility;
- two independent labelers and adjudicator;
- frozen 24-positive + 8-plausible-absent evaluation queries;
- eight separate development queries;
- later source-native probing of authorized media.

These remain required but are intentionally deferred until the host/model path is viable so the project does not create unnecessary protected-data governance state prematurely.

---

## 8. Current Authorization Boundary

Current state does **not** authorize:

- protected/archive media inspection or processing;
- corpus-root filesystem discovery;
- model/weights download;
- runtime/package/tool installation;
- host/VM/container provisioning;
- model inference or media-free smoke execution;
- provider/cloud inference or external product/runtime egress;
- scored Gate-0 execution;
- Gate 1–3 execution;
- editing/render/export;
- production promotion;
- destructive cleanup;
- topology expansion;
- weakening or reinterpreting the frozen Linux sandbox contract.

A separately authorized public-web research task may use external public sources only for model/license/runtime/compatibility evidence and may persist research findings on the planning branch.

Issue #17 remains inactive.

---

## 9. Important `NOT_OBSERVED` Facts

Still `NOT_OBSERVED` or unestablished:

- actual eligible Linux bwrap/Python child-boundary execution;
- actual network-deny behavior on an eligible host;
- concrete local semantic-model feasibility;
- media-free model smoke;
- real decoder/PTS behavior on authorized media;
- real artifact production/report closure;
- real indexing/query latency and resource use;
- real Gate-0 retrieval outcome;
- archive-scale performance;
- production behavior.

Do not infer these from synthetic implementation or planning research.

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
12. read the frozen Gate-0 experiment contract and prepared Issue #17 plan/Goal when relevant;
13. verify mutable/current facts against canonical GitHub state before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
