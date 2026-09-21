# Gate-2 Capability Partition and Codex Residual

**Run:** `run-20260922-chatgpt-c-gate2-v1`

## Node map

| Node | Class | State | Purpose |
|---|---|---|---|
| C-N1 | `CHATGPT_NATIVE` | COMPLETE | Reconstruct current Gate-2 authority, maturity, controller/candidate refs and dependency states. |
| C-N2 | `CHATGPT_NATIVE` | COMPLETE | Cross-check mainline FVS evidence against DEP-1..DEP-10 without evidence inflation. |
| C-N3 | `CHATGPT_NATIVE` | COMPLETE | Audit measurement, fault, recovery, retry and mechanism-selection contracts. |
| C-N4 | `CHATGPT_NATIVE` | COMPLETE | Draft a no-workload-selected real-outcome preregistration candidate. |
| C-P1 | `CHATGPT_PORTABLE_EXECUTABLE` | `NOT_OBSERVED` | Rerun exact certified-candidate synthetic tests/verifier if an exact snapshot can be materialized. |
| C-M1 | `CODEX_MAC_LOCAL_REQUIRED` | PARKED | Capture/accept exact Mac runtime/sandbox/tool identity for the future real Gate-2 study. |
| C-M2 | `CODEX_MAC_LOCAL_REQUIRED` | PARKED | Verify the exact honest B0 baseline is executable under the frozen upstream dependency set. |
| C-M3 | `CODEX_MAC_LOCAL_REQUIRED` | PARKED | Execute the authorized preregistered real workload serially and capture resource distributions. |
| C-M4 | `CODEX_MAC_LOCAL_REQUIRED` | PARKED | Execute deterministic interruption/restart/recovery observations required by the frozen protocol. |
| C-M5 | `CODEX_MAC_LOCAL_REQUIRED` | PARKED | Reproduce/classify the measured outcome and emit the machine disposition; no adoption action. |
| C-O1 | `OWNER_REQUIRED` | PENDING FUTURE | Authorize the exact bounded real Gate-2 workload and operation envelope. |
| C-O2 | `OWNER_REQUIRED` | CONDITIONAL | Explicitly authorize protected/archive media if the future workload would touch it. |
| C-O3 | `OWNER_REQUIRED` | PENDING FUTURE | Approve any new real-admission architecture/interface and its implementation plan if semantic verifier hardening is required. |
| C-O4 | `OWNER_REQUIRED` | CONDITIONAL | Separately authorize evaluation/adoption of a named mechanism if and only if BR-8 is validly reached. |
| C-O5 | `OWNER_REQUIRED` | CONDITIONAL | Decide any Gate promotion; no run self-promotes. |

## Mac-local residual details

### C-M1 — Runtime/sandbox identity

**Why local evidence is required:** DEP-9 is specifically about the accepted real runtime/sandbox identity,
and performance/resource claims are environment-bound.

**Unlocks:** DEP-9.

**Owner authority:** environment inspection itself may stay within a future approved measurement envelope;
any protected media, provider/model change, or new sandbox privilege requires explicit authority.

**NONE versus mechanism:** this node cannot justify a mechanism. Failure to establish identity yields
BR-9/BR-2 style invalidity, not a deficit.

### C-M2 — Honest B0 executable baseline

**Why local evidence is required:** Gate-2 may not measure a stub; the exact upstream baseline must execute
on the machine that will produce the real observations.

**Unlocks:** DEP-1 and contributes to DEP-6.

**Owner authority:** Gate-0 implementation/remediation must already be separately authorized and accepted;
Gate 2 must not repair it.

**NONE versus mechanism:** inability to satisfy the baseline precondition is BR-9, not mechanism evidence.

### C-M3 — Real workload distributions

**Why local evidence is required:** wall time, RSS, CPU, filesystem/IO behavior and workload completion are
Mac-local and workload-specific.

**Unlocks:** first real Gate-2 outcome evidence after DEP-5/6/9 and preregistration freeze.

**Owner authority:** exact workload authorization C-O1; C-O2 if protected/archive media is involved.

**NONE versus mechanism:** if every preregistered bound is met and all validity predicates hold, BR-1
supports `MECHANISM_JUSTIFIED=NONE`. A crossing alone is not enough for a mechanism.

### C-M4 — Restart/recovery

**Why local evidence is required:** recovery must be observed against the actual executable baseline and
real workload at deterministic interruption boundaries.

**Unlocks:** real R1-R6 evidence and any preregistered durability/recovery limb.

**Owner authority:** same workload/operation authority as C-M3; no new destructive or infrastructure
authority is implied.

**NONE versus mechanism:** passing falsification closes the relevant mechanism branch. A failure must be
reproduced and uniquely classified before BR-8 is even possible.

### C-M5 — Reproduction, classification and disposition

**Why local evidence is required:** it consumes the exact measurements and reruns needed for the frozen
study.

**Unlocks:** terminal real-study disposition.

**Owner authority:** no mechanism adoption is authorized by this node.

**NONE versus mechanism:**

- BR-1 => clean negative; `MECHANISM_JUSTIFIED=NONE`.
- BR-2/3/4/5/6/7/9 => no mechanism justified, but the run is invalid/inconclusive or unmapped rather than a
  baseline PASS.
- BR-8 => one smallest mechanism may be eligible for **later evaluation** only; `adoption=false`.
- actual adoption requires C-O4 plus a second separately preregistered simple-vs-candidate comparison.

## Exact trigger for future real Gate-2 work

Do not dispatch C-M3/C-M4/C-M5 until all of the following are simultaneously true:

1. DEP-1 closed by an accepted honest executable baseline receipt;
2. DEP-5 closed by an exact authorized workload;
3. DEP-6 closed by an exact immutable upstream dependency set;
4. DEP-9 closed by an accepted runtime/sandbox identity;
5. the real preregistration is fully concrete, numeric where required, semantically validated and frozen;
6. dispatch-time policy authority is effective;
7. any required real-admission verifier hardening has been separately designed, approved, implemented and
   verified if needed.

Until that trigger, the correct state is parked preparation, not speculative infrastructure work.
