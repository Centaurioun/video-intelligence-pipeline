# ROOT M — BOUNDED RECEIPT REMEDIATION CONTINUATION
## Resume the existing Root-M DeepSeek session

YOU ARE CONTINUING ROOT M — EDITORIAL / RENDER / QC SOFTWARE CLOSURE.

This is NOT a new Goal and NOT a redesign.

The owner explicitly authorizes a bounded continuation from the current durable Root-M head to close two load-bearing receipt/QC fail-open defects identified by owner/coordinator review.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned branch:
`execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure`

AUTHORIZED_CONTINUATION_START_SHA:
`ab113cb9b70e97147a2689df786ecea3094c1522`

Canonical main must still be:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Binding master design blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`

Binding master execution-plan blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`

Read-only owner/coordinator adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/reviews/ROOT_M_OWNER_COORDINATOR_REVIEW_BOUNDED_REMEDIATION_REQUIRED.md`

Expected adjudication blob:
`7ac57b739fd8f9ed8f433da95090b9668d7b4feb`

Read that adjudication in full before changing anything.

If the Root-M remote branch is not exactly at the authorized continuation SHA, or any binding blob differs, fail closed with:

`GOAL_BLOCKED_AUTHORIZATION`

Do not silently rebase, merge, or guess.

---

## 1. AUTHORITY

Existing Root-M write authority remains in force.

For THIS bounded continuation, prefer the minimum necessary paths.

Expected primary writable surfaces:

- `src/gate3/receipt.py`
- receipt/verifier-focused tests under `tests/gate3/**`
- Root-M durable Goal/problem state under
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**`

You may also modify another already-authorized Root-M surface only if the reproduced root cause proves it is genuinely necessary to close M-R1/M-R2.

Do NOT modify:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`
- K-owned semantic/multisource surfaces
- Root-H verifier
- canonical main
- sibling branches

No provider/model activity.
No model download.
No protected/archive media.
No production render/export.
No Gate promotion.
No force push.
No destructive Git.

Normal non-force pushes to the assigned Root-M branch are authorized.

---

## 2. DO NOT REOPEN THE WHOLE ROOT

Preserve the already-verified Root-M repairs unless a regression proves otherwise.

This continuation exists to close exactly two load-bearing defects:

```
M-R1 RECEIPT_NAMED_BYTE_STREAM_BINDING
M-R2 RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION
```

Do not turn this into a broad Gate-3 refactor.

The owner/coordinator review explicitly permits the remaining non-load-bearing residuals to stay routed to N/O unless they are proven necessary for M-R1/M-R2.

---

## 3. M-R1 — NAMED-BYTE STREAM IDENTITY

Current defect:

`gate3.receipt.verify_verifier_report` accepts internally self-consistent producer/verifier claims without independently establishing that the claimed/measured stream identity is true of the attestation's named bytes.

Root-M W8 already reproduced:

- actual named bytes select stream 1;
- forged persisted measurement says stream 0;
- forged attestation says stream 0;
- all internal booleans/digests agree;
- receipt reaches `m3_would_be_claimable=True`.

Required closure:

> Before a receipt/verifier-consumption path can treat stream identity as verified, it must independently bind the accepted stream identity to the named bytes.

Do not trust agreement among caller-authored records as measurement authority.

Use existing byte-bound Gate-3 measurement primitives where appropriate rather than inventing a weaker parallel parser.

Fail closed when:

- named bytes cannot be resolved;
- named bytes digest does not match the attestation input identity;
- actual selected video stream contradicts the claimed/measured stream;
- stream identity uses coercible bool/float lookalikes;
- measurement cannot be independently established.

---

## 4. M-R2 — ENDPOINT MEMBERSHIP

Current defect:

`endpoints_are_pts_members=True` is consumed as a self-certified boolean.

Root-M W8 reproduced an endpoint 7 being accepted over actual measured presentation PTS:

`(0, 40, 80)`

Required closure:

> If receipt/verifier consumption treats endpoint membership as verified, it must rederive membership from attributable named-byte presentation evidence and the actual subject endpoints.

A producer boolean is only a claim.

It is not authority.

If the persisted attestation/report does not carry enough attributable endpoint identity to rederive the predicate, fail closed or strengthen the already-authorized receipt/verifier record contract in the smallest compatible way.

Do NOT infer exact endpoints from seconds, nominal FPS, frame counts, or decode-order timestamps.

Presentation PTS/timebase rules remain binding.

---

## 5. TDD + SYSTEMATIC DEBUGGING

For each defect:

1. reproduce against the exact authorized continuation start;
2. preserve a compact durable reproduction;
3. establish the root cause;
4. write a behavioral RED regression;
5. implement the smallest fix;
6. obtain GREEN;
7. run scoped regression;
8. update Root-M Problem/disposition records.

Import/collection/tooling failures are not behavioral RED.

Do not weaken existing tests.

---

## 6. SUBAGENT STRATEGY

Keep the Root-M parent context clean.

Use fresh dependency-safe children where useful.

A good bounded split is:

- one read-only lane to independently reproduce M-R1 and inspect available byte-bound primitives;
- one read-only lane to independently reproduce M-R2 and map honest attestation endpoint fields;
- one writer lane for the minimal receipt implementation;
- one writer/test lane for adversarial negative controls if disjoint;
- one fresh post-fix falsification lane;
- one Root-G regression/compatibility lane.

Do not create overlapping concurrent writers.

Long reports stay file-backed.

Ordinary findings are handled autonomously.

---

## 7. REQUIRED FALSIFICATION AFTER REPAIR

Fresh read-only children that did not author the fix must attack:

### Stream binding
- named bytes actual stream 1 / forged claims stream 0;
- actual stream 0 / forged bool or float identity;
- wrong named-input digest;
- missing named bytes;
- ambiguous/unresolvable stream identity;
- honest positive control.

### Endpoint membership
- endpoint not present in measured presentation PTS but producer says true;
- decode-order-only tick;
- packet-only tick;
- nominal-FPS-derived endpoint;
- malformed endpoint type;
- honest measured presentation endpoint positive control.

### Regression
- Root-G exact PTS/timebase/evidence-digest invariants;
- existing Root-M preview/QC/receipt/verifier suite.

---

## 8. RESIDUAL ROUTING

Do not reopen the following unless they become causally required for M-R1/M-R2:

- M-DELTA-01 / M-DELTA-08 plan/digest symmetry;
- M-DELTA-05 schema_subset feature completeness;
- M-DELTA-06 absent docs/scripts references;
- M-OPEN-01 / M-OPEN-02 external plan-artifact readback/attempt identity;
- M-OPEN-03 generalized output-root architecture;
- low/info cleanup;
- K-owned revision-resume caller work.

If one of these becomes necessary for the receipt/QC chain to be coherent, promote it honestly to a blocker and close it if within Root-M authority.

---

## 9. FRESH VERIFICATION

At the exact repaired product state run at minimum:

- targeted M-R1/M-R2 tests;
- complete `tests/gate3`;
- complete `tests/vip_fvs`;
- full `tests` tree if practical in the existing authorized environment;
- compile/static/schema checks already used by Root M;
- workspace verifier;
- secret/path audit;
- exact changed-path scope audit;
- Root-G temporal/revision/evidence regressions;
- verification-before-completion.

Then:

1. fetch origin;
2. non-force push Root M;
3. fetch/read back;
4. prove local Root-M HEAD == remote Root-M HEAD;
5. prove canonical main unchanged.

---

## 10. TERMINAL SHA SEMANTICS

Report separately:

- `PRODUCT_TERMINAL_SHA` — last source/schema/test-changing commit;
- `FINAL_REMOTE_ROOT_M_SHA` — branch tip after durable handoff/state commit.

Also report:

- `PRODUCT_DELTA_PATH_COUNT`;
- `FINAL_BRANCH_DELTA_PATH_COUNT`.

Do not call the final docs-only handoff commit the product terminal.

---

## 11. SUCCESS CONDITIONS

Do NOT claim completion unless all are true:

```
ROOT_M_LOAD_BEARING_SOFTWARE_BLOCKERS=NONE
RECEIPT_NAMED_BYTE_STREAM_BINDING=PASS
RECEIPT_ENDPOINT_MEMBERSHIP_REDERIVATION=PASS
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

---

## 12. DURABLE HANDOFF

Update:

`.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json`

Preserve prior history.

Add explicit remediation fields for:

- M_R1_NAMED_BYTE_STREAM_BINDING
- M_R2_ENDPOINT_MEMBERSHIP
- PRODUCT_TERMINAL_SHA
- FINAL_REMOTE_ROOT_M_SHA
- PRODUCT_DELTA_PATH_COUNT
- FINAL_BRANCH_DELTA_PATH_COUNT
- ROOT_G_REGRESSION
- FRESH_FALSIFICATION_RESULT
- OPEN_LOAD_BEARING_SOFTWARE_BLOCKERS

---

## 13. TERMINAL RESPONSE

Return compactly:

```
STATUS=
PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-m-editorial-render-qc-software-closure

CONTINUATION_START_SHA=ab113cb9b70e97147a2689df786ecea3094c1522
PRODUCT_TERMINAL_SHA=
FINAL_REMOTE_ROOT_M_SHA=
REMOTE_DURABILITY=

M_R1_RECEIPT_NAMED_BYTE_STREAM_BINDING=
M_R2_RECEIPT_ENDPOINT_MEMBERSHIP=
ROOT_G_COMPATIBILITY=

CHANGED_PATHS_THIS_CONTINUATION=
PRODUCT_DELTA_PATH_COUNT=
FINAL_BRANCH_DELTA_PATH_COUNT=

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

`NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_REMEDIATED_ROOT_M; DO_NOT_MERGE_MAIN`

STOP.
