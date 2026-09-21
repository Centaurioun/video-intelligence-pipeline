# TASK PACKET — Real-Source FVS Compliance Remediation v1

**Packet ID:** `VIP-REAL-SOURCE-FVS-COMPLIANCE-REMEDIATION-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Current execution head to remediate:** `19ed9a31b4b50279066e0e0542644567ccc6855e`  
**Owner-approved design:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved implementation plan:** `cc55653ecfe5130997c94561ecb352ea36200a7d`  
**Canonical-main authority at packet creation:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Why this remediation exists

The implementation branch is remotely synchronized and most of the approved
architecture is implemented. Independent post-run review found a load-bearing
Task-7 compliance gap.

The current Task-7 analysis lane explicitly narrowed the approved architecture
from:

```
non-production preview
-> independent verifier
-> technical QC
-> digest-bound real preview receipt
```

to a preparation/decision-only lifecycle receipt that deliberately treats
rendering/verifier/QC as NOT_OBSERVED.

That narrowing contradicts the owner-approved design and corrected
implementation plan.

Current evidence at `19ed9a31...`:

1. `LocalPreviewAdapter` exists.
2. CLI exposes `prepare-real` and `resume-real`, but no preview command.
3. `vip_fvs.real_receipt.v1` is intentionally preparation/decision lifecycle
   only and rejects render/verification/QC fields.
4. Final certification certified that narrower Task-7 boundary instead of the
   exact approved spec/plan.

Therefore the prior terminal `READY` must not be treated as full implementation
completion until this bounded gap is closed.

This is NOT a new architecture milestone. Do not brainstorm or rewrite the
approved design. Implement the missing approved behavior only.

---

## 2. Exact approved authority to restore

Read these exact artifacts before any edit:

- approved spec:
  `20e7630b67901783a299b6f0168b3ac494caa0f6:docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md`
- approved corrected plan:
  `cc55653ecfe5130997c94561ecb352ea36200a7d:docs/superpowers/plans/2026-09-21-real-source-fvs-integration-implementation-plan.md`

Load-bearing spec requirements include:

- distinct `LocalPreviewAdapter`;
- explicit non-production preview command/capability;
- separate current preview authorization;
- actual preview execution evidence;
- verifier mechanics that independently re-derive source SHA, selected stream,
  measured PTS membership/tail rules, producer/verifier separation and evidence
  digests;
- fail-closed technical QC;
- real preview receipt that records actual preview/tool observations;
- NOT_OBSERVED only for unresolved provider/cloud, archive-scale,
  production/export, visual/audio inspection and OS-level egress claims;
- no production authority;
- no synthetic Gate-3 suite/M3 claimability leakage.

The current Task-7 lane memo is subordinate and may not narrow those
requirements.

---

## 3. Scope

Close only the missing Task-7/preview compliance boundary.

Do not rewrite Tasks 1–6 unless a focused failing test proves a compatibility
defect.

Do not broaden Gate-3 production architecture.

No real media is authorized in this remediation.

Use generated/synthetic local fixtures only.

Forbidden:
- historical real pilot video;
- any other developer/archive/protected real media;
- real preview/render;
- provider/cloud/API activity;
- model download/change;
- dependency installation;
- production export;
- Gate promotion;
- canonical-main merge/write;
- destructive Git.

---

## 4. Mandatory process

Use:

- `using-git-worktrees`
- `test-driven-development`
- `systematic-debugging`
- `receiving-code-review`
- `requesting-code-review`
- `verification-before-completion`
- `dispatching-parallel-agents` where independent

Do not reopen brainstorming/writing-plans.

First perform start sync:
- inspect root/worktrees/dirty state;
- fetch/prune;
- verify execution branch and main;
- safely synchronize execution branch;
- preserve unknown state;
- use isolated worktree.

---

## 5. Root-cause memo first

Before fixes, create:

`docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/ROOT_CAUSE.md`

It must compare:

- approved spec §§11–14 and §17;
- approved plan Task 7;
- current `src/vip_fvs/cli.py`;
- current `src/vip_fvs/real_receipt.py`;
- current `src/vip_fvs/local_preview.py`;
- Task-7 analysis/review/final-cert memos.

State the root cause explicitly:

`TASK7_SCOPE_NARROWING_OVERRAN_APPROVED_SPEC_PLAN`

Do not edit product code until this evidence is written.

---

## 6. Required remediation behavior

### A. Public preview CLI

Add the smallest explicit real preview command consistent with the existing CLI
style.

Preferred minimal command:

```
vip-fvs preview-real   --plan <sealed-real-plan.json>   --preview-authorization <authorization.json>   --source <local-source-path>   --output-root <dir>   --ffprobe-executable <path>   --ffmpeg-executable <path>   --run-id <id>   --attempt-id <id>
```

The exact option set may be adjusted only where the current typed
`PreviewAuthorization` contract requires it.

Requirements:
- load sealed `RealPlanArtifacts`;
- load/validate exact preview authorization;
- invoke `LocalPreviewAdapter`;
- then run independent real-preview verifier;
- then technical QC;
- then persist a real-preview receipt;
- output one compact JSON summary;
- never route to `SyntheticVerticalSliceServices`,
  `SyntheticRenderAdapter`, or `gate3.receipt.build_receipt`.

Do not rename existing `prepare-real` or `resume-real` unless a focused
compatibility test proves necessary.

### B. Real preview verifier

Implement a focused real-preview verifier, preferably:

`src/vip_fvs/real_preview_verifier.py`

It must independently re-derive and cross-check at minimum:

- source SHA against authorization/plan source identity;
- source byte count;
- selected stream identity;
- source timebase;
- source PTS interval membership against measured presentation-PTS evidence;
- plan/placement/mapping digests;
- preview authorization digest;
- preview output byte count + SHA;
- producer/verifier attempt separation;
- source before/after immutability evidence;
- tool/config digest bindings.

It may reuse low-level Gate-3 measurement/verification helpers only where their
semantics exactly match. It must not invoke the synthetic Gate-3 suite,
synthetic receipt or M3 claimability path.

Verifier output is MEASURED evidence and must be independently persisted.

### C. Real preview technical QC

Implement a focused real technical-QC boundary, preferably:

`src/vip_fvs/real_preview_qc.py`

It must fail closed on at least:

- missing/unreadable preview artifact;
- output digest/byte-count mismatch;
- no video stream;
- output stream ambiguity when the contract requires one selected stream;
- output duration/timing contradiction beyond the explicitly permitted
  source-PTS/timebase-derived bounds;
- source mutation;
- verifier disagreement;
- plan/placement/mapping/authorization digest mismatch.

QC produces technical MEASURED status only.
It does not imply editorial suitability, visual observation, audio observation,
production readiness or export authority.

### D. Distinct preview receipt

Do NOT mutate the semantic meaning of the already-shipped
`vip_fvs.real_receipt.v1` preparation/decision lifecycle record merely to make
it fit preview.

Add a distinct receipt profile, preferably:

- `src/vip_fvs/real_preview_receipt.py`
- `schemas/vip_fvs/real_preview_receipt.v1.json`

Required scope:

`LOCAL_REAL_NON_PRODUCTION_PREVIEW`

Required invariants:

- `production_eligible=false`
- `export_eligible=false`
- exact source revision/SHA;
- ReviewBundle record/dependency digests;
- HumanDecision digest;
- plan digest;
- placement digest;
- mapping digest;
- preview authorization digest;
- preview artifact digest + byte count;
- verifier artifact digest/status;
- QC artifact digest/status;
- attempt/run IDs;
- tool/config identities;
- actual preview execution recorded as OBSERVED/MEASURED;
- visual inspection NOT_OBSERVED unless a human actually inspected it;
- audio inspection NOT_OBSERVED unless a human actually inspected it;
- provider/cloud/archive-scale/production/export/OS-egress claims remain
  NOT_OBSERVED as appropriate.

Forbidden fields/claims:
- `m3_would_be_claimable`;
- synthetic-suite completeness;
- synthetic fixture identity;
- synthetic render receipt;
- Gate promotion.

Receipt must be closed-schema, canonical, digest-sealed, atomic and idempotent.

### E. Existing lifecycle receipt remains valid

Keep `vip_fvs.real_receipt.v1` for:
- preparation;
- awaiting editorial decision;
- ACCEPT/REJECT/MODIFY lifecycle;
- plan-built state.

Do not rewrite historical receipt evidence.

The new preview receipt is downstream of that lifecycle.

---

## 7. TDD requirements

Write RED tests before each product change.

Minimum new tests:

### CLI
- `test_preview_real_command_executes_preview_verify_qc_receipt`
- `test_preview_real_never_enters_synthetic_gate3_paths`
- `test_preview_real_requires_exact_preview_authorization`

### Verifier
- rejects source SHA mismatch;
- rejects selected-stream mismatch;
- rejects PTS interval not present in measured source presentation table;
- rejects plan/placement/mapping digest mismatch;
- rejects output digest mismatch;
- rejects producer/verifier same-attempt identity if independence contract
  requires distinct attempts.

### QC
- rejects verifier failure;
- rejects preview digest/size contradiction;
- rejects timing/stream contradiction;
- remains non-production/non-editorial.

### Receipt
- actual preview execution appears as measured artifact evidence;
- verifier + QC references/digests required;
- visual/audio remain NOT_OBSERVED absent human inspection;
- export/production eligibility always false;
- M3/synthetic fields rejected;
- schema validates emitted canonical record;
- readback idempotent.

### Integration
Using generated fixture media only:
```
sealed ReviewBundle
+ ACCEPT HumanDecision
+ sealed RealPlanArtifacts
+ synthetic exact PreviewAuthorization
-> LocalPreviewAdapter
-> real-preview verifier
-> technical QC
-> real-preview receipt
```

No real human/archive media.

---

## 8. Review and certification correction

After remediation, run a fresh reviewer whose authority is ONLY:

1. owner-approved spec `20e7630...`;
2. owner-approved plan `cc55653...`;
3. this remediation packet;
4. current branch diff.

The reviewer must explicitly answer:

- Is preview publicly invokable through the real CLI?
- Does preview remain separately authorization-gated?
- Is actual preview evidence independently verified?
- Does technical QC run on that evidence?
- Does the final preview receipt bind preview + verifier + QC?
- Does it avoid synthetic/M3 claimability?
- Does it remain export/production ineligible?
- Were only generated fixtures used?
- Are Tasks 1–6 preserved?

Do not certify against the prior narrowed Task-7 memo.

---

## 9. Verification matrix

At minimum run freshly:

```bash
PY=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python

git diff --check

PYTHONPATH=src:experiments:. $PY -m pytest tests/vip_fvs -q
PYTHONPATH=src:experiments:. $PY -m pytest tests/gate0 -q
PYTHONPATH=src:experiments:. $PY -m pytest experiments/persistent_local_index/tests -q

PYTHONPATH=src:experiments:. $PY -m pytest   tests/vip_fvs/unit/test_local_preview.py   tests/vip_fvs/unit/test_real_plan.py   tests/vip_fvs/unit/test_real_receipt.py   -q
```

Add all new preview-verifier/QC/receipt/CLI tests explicitly.

Run relevant Gate-3 synthetic regression to prove synthetic path remains
unchanged.

No real-media execution.

---

## 10. Remote durability

Continue on:

`integration/real-source-fvs-integration-v1`

After coherent accepted remediation batches:
- focused checks;
- forbidden-artifact/secret staging check;
- fetch;
- normal push;
- fetch/verify.

Before terminal response:
- persist root-cause + remediation receipt;
- push execution branch;
- require local/remote equality;
- verify canonical main unchanged.

Create:

`docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/REMEDIATION_RECEIPT.md`

---

## 11. Terminal conditions

Return success only if the full owner-approved architecture is now implemented
through the non-production preview receipt boundary.

Success token:

`REAL_SOURCE_FVS_COMPLIANCE_REMEDIATION_READY`

Terminal envelope:

```
REAL_SOURCE_FVS_REMEDIATION_DISPOSITION=READY
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
ROOT_CAUSE=TASK7_SCOPE_NARROWING_OVERRAN_APPROVED_SPEC_PLAN
PREVIEW_REAL_CLI=PASS
PREVIEW_AUTHORIZATION_GATE=PASS
REAL_PREVIEW_VERIFIER=PASS
REAL_PREVIEW_TECHNICAL_QC=PASS
REAL_PREVIEW_RECEIPT=PASS
REAL_PREVIEW_RECEIPT_SCOPE=LOCAL_REAL_NON_PRODUCTION_PREVIEW
REAL_PREVIEW_EXPORT_ELIGIBLE=NO
REAL_PREVIEW_PRODUCTION_ELIGIBLE=NO
SYNTHETIC_GATE3_PATH_ISOLATED=PASS
VIP_FVS_TESTS=<summary>
GATE0_TESTS=<summary>
PERSISTENT_INDEX_TESTS=<summary>
GATE3_SYNTHETIC_REGRESSION=<summary>
FINAL_SPEC_PLAN_REVIEW=PASS
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
PROVIDER_NETWORK_ACTIVITY=NO_OBSERVED
MODEL_DOWNLOAD=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize an exact developer-local real-source prepare acceptance run; preview remains a separate later authorization.
```

On a true hard stop return:

```
REAL_SOURCE_FVS_REMEDIATION_DISPOSITION=BLOCKED
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha or unobserved>
BLOCKER=<exact blocker>
SAFE_WORK_PUSHED=<YES|NO>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=<one sentence>
```
