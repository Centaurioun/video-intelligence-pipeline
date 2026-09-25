# ROOT M — THIRD NARROW PROVENANCE REMEDIATION CONTINUATION
## Resume the existing Root-M DeepSeek session

YOU ARE CONTINUING ROOT M — EDITORIAL / RENDER / QC SOFTWARE CLOSURE.

This is NOT a new Goal and NOT a broad Gate-3 redesign.

The owner explicitly authorizes one narrow continuation from the current durable Root-M head to close the remaining load-bearing attestation/provenance identity defect identified by owner/coordinator review.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned execution branch:
`execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure`

AUTHORIZED_CONTINUATION_START_SHA:
`be2fdf1e9a4d293765578db5980d7a075a2ff4a6`

Canonical main must still be:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Binding master design blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`

Binding master execution-plan blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`

Read-only owner/coordinator adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_M_THIRD_OWNER_COORDINATOR_REVIEW_REMEDIATION_REQUIRED.md`

Expected adjudication blob:
`1880a6f4d8fba5fa137a41a809da55167e8816be`

Read that adjudication in full before changing anything.

If the Root-M remote branch is not exactly at the authorized continuation SHA, or any binding blob differs, fail closed with:

`GOAL_BLOCKED_AUTHORIZATION`

Do not silently rebase, merge, or guess.

======================================================================
1. AUTHORITY
======================================================================

Existing owner-authorized Root-M write authority remains in force.

For THIS continuation, restrict writes to the minimum surfaces genuinely required by the reproduced provenance defect.

Expected primary writable surfaces:

- `src/gate3/receipt.py`
- `src/gate3/qc.py`
- `src/gate3/evidence.py` and/or `src/gate3/authority.py` only if a shared Gate-3-local helper is the smallest correct implementation
- receipt/QC/provenance-focused tests under `tests/gate3/**`
- directly relevant existing Root-M VIP-FVS receipt/QC tests if required
- Root-M durable state under
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**`

Do NOT modify:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`
- K/J/I/L-owned surfaces
- Root-H workspace verifier
- canonical main
- sibling branches.

No provider/model activity.
No model download.
No protected/archive media.
No production render/export.
No Gate promotion.
No destructive Git.
No force push.

Normal non-force pushes to Root M are authorized.

======================================================================
2. PRESERVE THE ALREADY-ACCEPTED M-R1 / M-R2 CLOSURES
======================================================================

Do not reopen or weaken:

- M-R1 receipt named-byte stream binding;
- M-R2 endpoint membership rederivation;
- exact source-native PTS/timebase authority;
- Root-G compatibility;
- named-byte remeasurement;
- selector discipline;
- fail-closed parser behavior already repaired;
- honest non-zero video-track claimability.

This continuation closes a provenance identity seam around those already-accepted measurements.

======================================================================
3. M3-R1 — ATTESTATION EVIDENCE-DIGEST BINDING
======================================================================

Current defect:

The Gate-3 verifier producer emits:

```
att["evidence_digest"] =
    authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, att)
```

but receipt consumption currently accepts:

- missing `evidence_digest`;
- malformed/forged `evidence_digest`;
- an attestation whose evidence-bearing projection was modified after persistence without a corresponding valid declared identity.

The attestation evidence projection intentionally covers:

- subject_assertion_refs;
- named_inputs / named_input_digest;
- method;
- configuration_digest;
- observed_result;
- agreement;
- independent_of_producer;
- tool_and_runtime_identity;
- every observation and its evidence reference.

Required property:

> Any load-bearing consumer that treats a persisted verifier attestation as evidence must independently recompute the attestation evidence identity and require the persisted declared digest to match before that attestation can support PASS/claimability.

Use:

`authority.assert_evidence_digest(RECORD_KIND_ATTESTATION, att)`

or an exactly equivalent Gate-3-local recomputation.

Required behavior:

- missing digest -> named fail-closed refusal;
- malformed digest -> named fail-closed refusal;
- wrong digest -> named fail-closed refusal;
- correct digest -> continue to all existing independent checks;
- digest correctness alone never substitutes for named-byte/stream/PTS/attempt/subject/reference binding.

Do not convert the evidence digest into a signature or claim tamper-proof authenticity that it does not provide.

It is a deterministic evidence identity/check within the existing evidence chain.

======================================================================
4. M3-R2 — OBSERVED-EVIDENCE-REF MUST BIND TO THE CONSUMED SUPPORT IDENTITY
======================================================================

Current defect:

`gate3.qc.may_consume_for_binding_origin`:

1. locates an observation for the subject;
2. requires `observed_evidence_ref` to look like a 64-hex digest;
3. independently recomputes the support record's evidence identity;
4. but does NOT require the two identities to be equal.

Thus an attestation may claim it observed evidence A while QC actually consumes evidence B for the same subject.

Required property:

```
observation.observed_evidence_ref
==
authority.evidence_digest(kind, consumed_support_record)
```

for every load-bearing support item consumed for a technical PASS.

Also preserve:

- support record's own declared evidence_digest, when present, must equal recomputation;
- source_content_digest binding;
- subject identity binding;
- stream binding;
- named-byte authority;
- per-evidence uniqueness / no laundering.

An arbitrary 64-hex value is not evidence provenance.

======================================================================
5. SELF-REHASH / EXTERNAL-BINDING DISCIPLINE
======================================================================

Fresh falsification must distinguish:

A. mutation without recomputing the attestation digest;
B. mutation plus recomputing the attestation digest.

Case A must fail the attestation digest check.

Case B must still fail if the mutation breaks any independently bound fact, including:

- subject_assertion_refs;
- expected verifier attempt;
- named input bytes/digest;
- stream identity;
- endpoint identity;
- observed_evidence_ref versus consumed support evidence;
- verifier/producer disjointness;
- any externally bound receipt/run identity.

Do not claim that a self-hash alone protects against an attacker who can rewrite and rehash the whole record.

The security/evidence property is composition of independent bindings.

======================================================================
6. ITEMS THAT REMAIN OUT OF THIS CONTINUATION
======================================================================

Do NOT broaden this continuation merely to clean up all Gate-3 debt.

The following remain routed to N/O unless they become directly necessary for M3-R1/M3-R2:

- M-OPEN-13 source_frame/tick-domain verifier asymmetry;
- M-OPEN-14 persisted measurement-record byte-source naming redesign;
- M-OPEN-15 malformed discriminating-control exception normalization;
- prior M-DELTA-01/02/03/05/06/08/09/10;
- prior M-OPEN-01..11;
- generalized output-root architecture;
- cross-root revision-resume caller integration.

If one of them becomes causally necessary to close the provenance identity chain, promote it explicitly rather than silently modifying unrelated surfaces.

======================================================================
7. EXECUTION METHOD
======================================================================

Keep the Root-M parent context clean.

Use dependency-safe subagents.

Recommended bounded lanes:

- one read-only reproduction lane for missing/wrong attestation evidence_digest;
- one read-only provenance lane for observed_evidence_ref mismatch;
- one writer lane for the minimum shared attestation-consumer fix;
- one writer/test lane for QC evidence-ref binding if path-disjoint;
- one fresh forgery lane;
- one honest-path/Root-G regression lane.

No overlapping concurrent writers.

Use TDD.
Use systematic-debugging for unexpected failures.
Use fresh falsification after repairs.
Use verification-before-completion before terminal claim.

======================================================================
8. REQUIRED FRESH FALSIFICATION
======================================================================

Fresh lanes that did not author the repair must attempt at least:

ATTESTATION DIGEST
- remove evidence_digest;
- non-string evidence_digest;
- malformed-length/non-hex evidence_digest;
- valid-shape but wrong digest;
- mutate observation after persistence without rehashing;
- mutate method/config/tool identity without rehashing;
- honest producer positive control.

COMPOSED BINDING
- mutate observation and recompute attestation digest but break named-byte binding;
- mutate subject_assertion_refs and recompute digest;
- mutate verifier_attempt_id and recompute digest;
- mutate observed_evidence_ref to arbitrary 64-hex and recompute digest;
- preserve all facts and correctly recompute digest as positive control.

QC SUPPORT IDENTITY
- observed_evidence_ref != recomputed support evidence identity -> BLOCKED;
- missing observed_evidence_ref -> BLOCKED;
- malformed observed_evidence_ref -> BLOCKED;
- exact matching recomputed evidence identity -> PASS when all other conditions pass;
- duplicate evidence laundering remains refused.

REGRESSION
- M-R1 stream forgeries still refused;
- M-R2 endpoint forgeries still refused;
- honest CFR claimability still passes;
- honest audio-first sole-video-track ordinal-1 case still passes;
- Root-G temporal/revision/evidence regressions remain green.

======================================================================
9. VERIFICATION
======================================================================

At exact final product state run at minimum:

- targeted attestation-digest tests;
- targeted QC observed-evidence-ref tests;
- complete `tests/gate3`;
- complete `tests/vip_fvs`;
- full `tests` tree if practical in the existing authorized runtime;
- Root-G regression subset;
- compile/static/schema checks used by Root M;
- workspace verifier for observation;
- secret/path audit;
- exact changed-path scope audit;
- verification-before-completion.

Then:

1. fetch origin;
2. non-force push Root M;
3. fetch/read back;
4. prove local Root-M HEAD == remote Root-M HEAD;
5. prove canonical main unchanged.

No test weakening.

======================================================================
10. SHA SEMANTICS
======================================================================

Report separately:

- `PRODUCT_TERMINAL_SHA` = last source/schema/test-changing commit;
- `FINAL_REMOTE_ROOT_M_SHA` = branch tip after durable handoff/state commits.

Do not label a docs-only handoff commit as product terminal.

======================================================================
11. SUCCESS CONDITIONS
======================================================================

Do NOT claim completion unless all are true:

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE

ATTESTATION_EVIDENCE_DIGEST_BINDING=PASS
OBSERVED_EVIDENCE_REF_BINDING=PASS

M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS

ROOT_G_COMPATIBILITY=PASS
ROOT_M_TESTS=PASS

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
```

======================================================================
12. DURABLE HANDOFF
======================================================================

Update:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json`

Preserve prior history.

Add/update:

- THIRD_CONTINUATION_START_SHA
- PRODUCT_TERMINAL_SHA
- FINAL_REMOTE_ROOT_M_SHA
- M3_R1_ATTESTATION_EVIDENCE_DIGEST
- M3_R2_OBSERVED_EVIDENCE_REF
- M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING
- M_R2_RECEIPT_ENDPOINT_MEMBERSHIP
- ROOT_G_COMPATIBILITY
- FRESH_FALSIFICATION_RESULT
- OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS
- REMAINING_N_O_RESIDUALS

======================================================================
13. TERMINAL RESPONSE
======================================================================

Return compactly:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-m-editorial-render-qc-software-closure

THIRD_CONTINUATION_START_SHA=be2fdf1e9a4d293765578db5980d7a075a2ff4a6
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_M_SHA=
REMOTE_DURABILITY=

M3_R1_ATTESTATION_EVIDENCE_DIGEST=
M3_R2_OBSERVED_EVIDENCE_REF=

M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=
ROOT_G_COMPATIBILITY=

CHANGED_PATHS_THIS_CONTINUATION=
TEST_SUMMARY=
WORKSPACE_VERIFIER=
FRESH_FALSIFICATION_RESULT=

OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS=
REMAINING_N_O_RESIDUALS=

PROTECTED_MEDIA_ACTIVITY=NONE
PRODUCTION_RENDER_ACTIVITY=NONE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
GATE_PROMOTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO

HANDOFF_PATH=.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json

NEXT_SAFE_ACTION=
```

For a clean terminal:

`NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_THIRD_REMEDIATED_ROOT_M; DO_NOT_MERGE_MAIN`

STOP.
