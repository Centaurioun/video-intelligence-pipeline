# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@8681a922d944e2db11c6f4353a420ca31f493ace`  
**Current planning evidence:** `planning/superpowers-orchestration-v2@fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`  
**Latest reconciliation:** `docs/audits/2026-09-13-gate0-model-acquisition-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified canonical repository evidence override this summary.

---

## 1. Current State

Gate-0 synthetic implementation:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 maturity:

`M3_SYNTHETIC_READY`

Pilot-1 terminal disposition:

`PILOT_1_COMPLETE`

Current orchestration topology:

`KEEP_2_CONTROLLERS`

Prepared real Gate-0 Goal:

`INACTIVE`

No three-/four-controller expansion, protected-corpus processing, runtime installation, host provisioning, model execution/smoke, or scored Gate-0 execution is authorized by current state.

---

## 2. Pilot-1 Certified Evidence

- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`
- `CONTINUATION_BASE_SHA = da0eaa57e453a953bfdc2353288b1f032f875ba6`
- `CERTIFIED_CANDIDATE_SHA = a833667d4a541849bd4fad6be027281d21632bd3`
- `CLOSEOUT_HEAD_SHA = f7dc1ad45a75f586aa940a8c7736c63664a4a4f6`
- Issue #16 remote evidence: `origin/issue16/pilot1-concurrency-closure@c3e56e8741927798ca3cbf00d18a68f81ba71930`
- fresh Issue #16 recertifier A/B/C: PASS

This is orchestration evidence only, not retrieval-quality or real-media evidence.

---

## 3. Real Gate-0 Planning, Research, and Acquisition

Prepared readiness plan:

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

Model/host research:

`docs/research/gate0/2026-09-13-model-host-research.md`

Research blob:

`5d4fc9847ff1f8ce26ac52551277ba5bc11927d2`

The research selected Google `google/siglip-base-patch16-224` as the preferred Gate-0 semantic model candidate.

### Durable acquisition

Acquisition planning/evidence head:

`planning/superpowers-orchestration-v2@fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`

Acquisition disposition:

`MODEL_ACQUISITION_COMPLETE`

Frozen model identity:

`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Acquisition receipt:

`docs/model-acquisition/gate0/siglip-base-patch16-224/acquisition-receipt.md`

Receipt blob:

`61723f17a96227a886fe6b5bfe42f1be0c9bf279`

Artifact manifest:

`docs/model-acquisition/gate0/siglip-base-patch16-224/artifact-manifest.json`

Manifest blob:

`f801383f406fae7aa6a9b4916ad16df4bc245f8c`

Primary acquired weights:

`model.safetensors`

Measured SHA-256:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

The remote manifest records ten files; eight repository files were acquired, `.gitattributes` was excluded as repository metadata, and duplicate `pytorch_model.bin` was deliberately not acquired. Model binaries remain outside Git.

Acquisition license disposition:

`LICENSE_AUDIT_CONDITIONAL`

Remote-code metadata disposition:

`REMOTE_CODE_NOT_REQUIRED`

Independent acquisition reconciliation:

`docs/audits/2026-09-13-gate0-model-acquisition-reconciliation.md`

---

## 4. Current Prerequisites

The former implementation-missing blocker was an authority error and remains removed. Canonical `main` contains the Gate-0 synthetic runtime, CLI, launcher attestation, stages, temporal/extraction logic, schemas, fixtures/tests, verifier, and implementation receipt.

Synthetic implementation/CLI/schema/verifier/temporal surface: `READY`.

### Model artifact identity / provenance

The model-selection and acquisition-identity prerequisite is substantially narrowed:

- exact immutable model revision: `READY`;
- acquired required model/config/processor/tokenizer artifacts: `READY` for acquisition scope;
- local byte-level model provenance/digests: `READY` for acquisition scope;
- acquisition-time model-card/publisher license evidence: `LICENSE_AUDIT_CONDITIONAL`;
- arbitrary repository remote code: not required by metadata audit.

This does not establish executable runtime feasibility.

### Host / sandbox

`BLOCKED_PREREQUISITE`

The observed planning host is macOS/arm64. The frozen real Gate-0 boundary requires an eligible Linux environment with literal `/usr/bin/bwrap`, literal `/usr/bin/python3.11` reporting Python 3.11.9, exact bwrap argv/mount/clearenv/network-deny behavior, child sentinel, and decoder/runtime resolution inside the sandbox.

CPU-only Linux x86_64 remains the preferred first-smoke host class in principle. No eligible host has been provisioned or measured.

### Runtime / dependency closure

`BLOCKED_PREREQUISITE`

Still unresolved:

- exact Python 3.11.9-compatible runtime/package lock;
- wheel/package hashes and dependency licenses;
- Transformers/PyTorch/tokenizer/SentencePiece/Pillow/safetensors/native-library closure;
- runtime installation on the intended Linux host;
- FFmpeg/ffprobe resolution inside the frozen sandbox;
- offline/no-egress loading behavior in the real child process;
- representation dimension observed at runtime;
- deterministic media-free smoke;
- RAM/storage/throughput/resource measurements.

Overall prerequisite state remains blocked on host + runtime + later smoke, not on model identity/acquisition.

---

## 5. Immediate Next Action

Do **not** activate Issue #17.

Do **not** install the SigLIP runtime on the current macOS planning host as evidence for Gate-0 execution readiness.

Do **not** provision a Linux host/VM/container yet without a bounded executable plan.

The next step is **planning only** for the coupled Linux-host/runtime installation sequence using the now-acquired immutable SigLIP bundle.

That planning task must:

1. derive the exact Linux host acceptance target from the frozen `/usr/bin/bwrap` + `/usr/bin/python3.11` 3.11.9 contract;
2. determine whether the preferred target should be an already-existing Linux x86_64 host, a newly provisioned local VM, or another explicitly local/non-cloud environment;
3. define the exact runtime/package dependency-resolution and lock procedure for the acquired SigLIP revision without installing it yet;
4. keep host provisioning and package/runtime installation as separately authorized execution steps;
5. define how the acquired model bundle will be transferred/mounted into the Linux environment without treating the current macOS staging path as a production policy;
6. define the later media-free sandbox/model smoke and its pass/fail evidence;
7. preserve the current Gate-0 contract rather than weakening it for convenience.

Only after that host/runtime plan is independently reconciled should provisioning or installation be authorized.

---

## 6. Deferred User Inputs

Before Issue #17 activation the project still requires:

- owner-approved already-local corpus identity/root;
- discovery and processing authorization/policy, retention, expiry/revocation, and zero-egress boundary;
- source/session/revision/copy-relation inventory and split feasibility;
- two independent labelers and adjudicator;
- frozen 24-positive + 8-plausible-absent evaluation queries;
- eight separate development queries;
- later source-native probing of authorized media.

These remain intentionally deferred until host/runtime/model smoke feasibility is established.

---

## 7. Current Authorization Boundary

Current state does not authorize protected-media access, corpus-root crawling, runtime/package/tool installation, host/VM/container provisioning, model execution/smoke, provider/cloud inference, scored Gate-0 execution, Gates 1–3 execution, editing/render/export, production promotion, destructive cleanup, topology expansion, or weakening of the frozen Linux sandbox contract.

The acquired SigLIP bundle may be treated as a frozen external model asset for later separately authorized host/runtime work. Its existence does not itself authorize installation or execution.

Issue #17 remains inactive.

---

## 8. Important `NOT_OBSERVED` Facts

Still `NOT_OBSERVED` or unestablished:

- eligible Linux bwrap/Python child-boundary execution;
- actual network-deny behavior on that host;
- complete Python 3.11.9 dependency closure;
- model load/processor execution;
- runtime representation dimension and finite-vector behavior;
- deterministic media-free smoke;
- FFmpeg/ffprobe behavior inside the real sandbox;
- real decoder/PTS behavior on authorized media;
- real artifact/report closure;
- indexing/query latency and resource use;
- real Gate-0 retrieval outcome;
- archive-scale and production behavior.

Do not infer these from acquisition, research, or synthetic implementation.

---

## 9. Fresh-Session Rule

A fresh agent should read, in order: `AGENTS.md`; `docs/INDEX.md`; `docs/project/00_PROJECT_CHARTER.md`; this file; `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`; `docs/project/STATE_MAINTENANCE_PROTOCOL.md`; post-Issue16 reconciliation; Gate-0 preflight authority correction and corrected preflight; host/model decision record and reconciliation; model/host research and research reconciliation; SigLIP acquisition receipt/manifest and acquisition reconciliation; then the frozen Gate-0 contract and prepared Issue #17 plan/Goal when relevant. Verify mutable/current claims against GitHub before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
