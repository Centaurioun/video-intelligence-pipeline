# Planning closeout — Gate-0 Recovery Evidence-DAG **implementation plan**

**Run:** `run-20260920-gate0-recovery-evidence-dag-implementation-plan`
**Owner:** main agent (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator and
sole plan author.

```
PRIMARY_DISPOSITION          = GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK
PLAN_READY_FOR_OWNER_REVIEW  = NO
IMPLEMENTATION_AUTHORIZED    = NO
EXECUTION_METHOD_STARTED     = NO
SUBAGENT_DRIVEN_DEVELOPMENT_INVOKED = NO
EXECUTING_PLANS_INVOKED      = NO
```

---

## 1. Subject identity

```
CERTIFIED_SPEC_SUBJECT   9c9d1f7e63b7015cf628aadfd493210a430c02f7
CERTIFIED_SPEC_BLOB      c2011ad8874a24d8d3459e20cf6d89d53472ccc1
CERTIFIED_SPEC_SHA256    c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
CERTIFIED_SPEC_LINES     1494
OWNER_SPEC_REVIEW        APPROVED
PLAN_PATH                docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
PLAN_FREEZE_COMMIT       7e849a4f76060b05961c2b6041a267db6fb0f6bf
PLAN_BLOB                827ad4e19f56812562dc93376a36f33204800a8d
PLAN_SHA256              2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
PLAN_LINES               4763
TASKS                    17
TRACEABILITY_ROWS        65
SUBPROJECT_DECOMPOSITION_REQUIRED   NO (one coherent plan; the S/N/Tier-1 chain is one dependency chain)
```

The plan was frozen **once** and touches exactly one path. `git diff 7e849a4f..HEAD -- <plan>` is **empty**:
no character of the plan was changed after the freeze, and none will be in this turn.

---

## 2. What the turn did

* Verified the base and the certified subject independently (controller `8a5e4fd9…`, main `e551bec3…`,
  spec commit/blob/sha256/lines all exact), and re-verified the revision-7 certification's 4/4 lanes and
  passing parent check.
* Dispatched four `REVIEW_ONLY` analysis lanes from one base — current implementation map, spec
  traceability, test/adversarial map, and rev-9 delta — and reconciled their findings against repository
  bytes rather than by vote.
* Measured the baseline regression at the base commit with the repository's pinned interpreter:
  `1028 passed, 2 deselected`.
* Locked a file map (15 new Evidence-DAG modules, 1 new CLI, 18 new test files, 3 modified paths) and
  wrote a 17-task TDD plan with exact files, interfaces, RED/GREEN steps and real code.
* Froze the plan once and dispatched three `REVIEW_ONLY` plan-review lanes from that exact freeze.
* Independently re-derived the review findings, including by direct execution.

---

## 3. Review verdicts

| Lane | Verdict | Memo commit | Memo blob (lane branch) |
|---|---|---|---|
| `PR1-spec-coverage-traceability` | **`PR1_BLOCKED`** | `fc6f129d6611211215ee9e2437540e1b1a20581b` | `ad2fe4a5ede4e942d875628a914c73d331cace0d` |
| `PR2-executability-tdd-interfaces` | **`PR2_BLOCKED`** | `eb5b473a761c05afc12484e65baef54618b0d88c` | `399c60fadc781b3f5b25f5e0b7a7b8441a38c23c` |
| `PR3-authority-safety-boundary` | **`PR3_BLOCKED`** | `cfe70a1bb45e9b1c498a8bb71054eaf9e2b50a45` | `db6f40946215719abc87f91a784f8a04a1c6dd2c` |

Memos preserved under `docs/agent-runs/<run>/lanes/`; the controller-branch copies required local-user-path
substitutions and one pattern-literal de-inlining (run ledger §8). Lane-branch originals and
pre-sanitization copies remain preserved in Git.

**Pass condition not met.** `PLAN_READY_FOR_OWNER_REVIEW = NO`. Per the governing instruction, a material
review finding means `PLAN_NEEDS_WORK` and STOP — the plan was **not** edited after its freeze, and no
hidden post-review fix was made.

---

## 4. Parent independent verification of the blockers

No majority vote was taken. The parent re-derived the findings against the frozen plan and, for the
highest-impact ones, executed the plan's own code paths. **All of the following are confirmed material.**

**PB-1 — systemic: the Git tree builder cannot address nested paths (CONFIRMED BY EXECUTION).**
`GitObjectStore.create_tree` pipes entries such as `inputs/S1.render-input.json` and `seal/identity.json`
straight into `git mktree`, which rejects any entry path containing `/`:

```
$ git --version
git version 2.55.0
$ printf '100644 blob %s\tREADME.md\n' "$B" | git mktree      # flat    → exit 0
$ printf '100644 blob %s\tinputs/S1.json\n' "$B" | git mktree # nested  → exit 128
fatal: path inputs/S1.json contains slash
```

Tasks 4, 6, 8, 9, 13, 17 and the orchestrator all build nested trees, so none of them is implementable as
written. Task 2's own tests use flat paths and therefore hide the defect. Fix direction: a recursive tree
builder (per-directory `mktree` bottom-up, or `git update-index --add --index-info` + `write-tree`).

**PB-2 — Task 1 GREEN unreachable (CONFIRMED MECHANICALLY).** The plan's registry defines **29** predicate
ids while its own test asserts `len(C.EVIDENCE_DAG_PREDICATE_IDS) == 31`. The certified spec's
`TABLE-PREDICATES` has 29 rows over 29 ids (`P1…P25` with `P3a/P3b`, `P5a/P5b`, `P18a/P18b/P18c`). The
"31" figure was the plan author's error.

**PB-3 — Task 3's synthetic image builder is malformed (CONFIRMED BY INSPECTION OF THE PLAN'S OWN CODE).**
The builder writes `hashlib.sha256(blob).hexdigest().encode()` — **64** ASCII bytes — into 32-byte
`CodeDirectory` digest slots, growing the `bytearray` past its declared length; it sets
`ident_offset = 48`, which is exactly the `teamOffset` field the parser reads for version ≥ `0x20200`, so
`team_identifier` parses empty; and it patches `nSpecialSlots` at offset `+28` when the field is at `+24`.
Three of the seven parser tests cannot pass on the frozen text.

**PB-4 — Task 4's `P2` check contradicts its own derivation.** `derive_authority` computes
`generation_ordinal` without an ancestry traversal while `evaluate_p2` recomputes it with one, so the
recomputed identity differs and the test's `SATISFIED` assertion becomes
`GENERATION_IDENTITY_COLLISION`.

**PB-5 — hash-domain confusion across Tasks 6, 11 and 17.** Content `sha256` digests are compared against
git **blob object ids** (`sha1` in this repository) in `evaluate_p18b` and `_preimage_exists`. P18b
immutability, Mode-A resolution, and the anti-laundering tests therefore cannot pass, and `P20` Mode B
condition 3 ("the verifier demonstrates that no path hashes to the recorded digest") is **vacuous** — the
retention closure would accept anything.

**PB-6 — Task 7's projection and `P13` domain are wrong in both directions.** `build_projection` creates no
member for slots −4/−6, yet the test indexes `projection.members` for those slots (`StopIteration`/`KeyError`);
and `evaluate_p13` scans `projection.members`, which **includes the opaque `CodeDirectory`** (contradicting
spec `P13`/§12.4 item 8 and the plan's own decision D4) while **never scanning `identity.json`**, a retained
textual projection member. That is a privacy-domain narrowing and a privacy-domain widening at once.

**PB-7 — Task 9's `S8` tests cannot pass as written.** `extract_s8_bytes(PAYLOAD)` returns `PAYLOAD`
verbatim, so the plan's "serializations differ" assertion fails; `evaluate_p8` lets the extraction
`ValueError` escape instead of failing closed with `S8_NOT_RETAINED_EXACTLY`; and the "inert" transform
actually rewrites the payload, so the plan's own test cannot establish `NON_LOAD_BEARING`.

**PB-8 — Task 13's package tests cannot pass and `P21` is unsatisfiable.** `hash_blob` uses
`hash-object` **without** `-w`, so blobs referenced by the new tree are not in the object database;
`evaluate_p21` uses an unfiltered `git diff --name-status` instead of the spec's
`--diff-filter=MDRT`, so a **legitimate additive hop fails** and Tier-1 row 16 can never be satisfied; and
`added_paths` includes the `S8` path while the test asserts equality with `PACKAGE_RESULT_PATHS.values()`.

**PB-9 — the Tier-1 registry is incomplete and coverage over-blocks.** `register_predicates` registers
**25 of 29** ids (`P10` has no implementation anywhere in the plan; `P22`/`P23`/`P24` are unregistered),
while `evaluate_p23` counts only `kind == "capability"` rows, so the aggregate row's `P22` is reported
unguarded and `tier1_gate_state()` is permanently `FAILED`. The certified spec's `P23` domain is *every*
`MACHINE_REQUIRES_TIER1` predicate other than `P23` — `P22` included.

**PB-10 — Task 16 violates the plan's own execution boundary.** The script replacement calls
`/usr/bin/codesign` by absolute path while the test shims `codesign` on `PATH` only, so the test would run a
**real `codesign`**; and the line-range replacement removes the `BUILD_ROOT` definition while retained lines
still reference `$BUILD_ROOT` under `set -euo pipefail`, so the script aborts and the test's
`returncode == 0` cannot hold.

**PB-11 — load-bearing requirements with no implementation or no test.** `P10` (entitlement key closure) has
no implementation and no test (Tier-1 row 9 permanently unverifiable); `P24` is implemented but never
registered (row 17); `V-18` class A (the security-branch selector prohibition) has no implementation and no
test. The plan's Self-Review A claim "Gap count: 0" is therefore **not supported** by the frozen text.

**PB-12 — interface, enumeration and arithmetic gaps.** Task 15 declares `EvidenceDagRun` methods
(`authority`, `snapshot`, `anchor`, `seal`, `measure`, `results`, `package`) that its shown implementation
never defines and that no task implements; the CLI returns a not-wired sentinel for every command; Task 16
authorizes editing `tests/gate0/unit/test_stage_b_build_script.py`, which the plan's own "Leave unchanged
(explicitly)" list forbids; Task 17's Step 3 mandates fixes in other tasks' modules while its Step 6
commits only the test file (an impossible commit boundary); several traceability rows cite test names or
files that do not match the tasks; and the Step-4 pass counts and the final regression figure
(`1133`) disagree with the tests actually written (`1136`).

**None of these is spec widening and none is a Gate-1/2/3 leak.** `SPEC_WIDENING = NONE`
(all three lanes); `GATE_LEAKAGE = NONE`; `REV9_AUTHORITY_INVERSION = NONE`;
`LIVE_GENERATION_B = NO`; `LIVE_PROVIDER_NETWORK = NO`; `PROTECTED_MEDIA = NO`; `MODEL_DOWNLOAD = NO`;
`DEPENDENCY_INSTALL = NO`; `GATE_PROMOTION = NO`; `DESTRUCTIVE_GIT = NO`;
`IMPLEMENTATION_AUTHORIZATION_CLAIMED = NO`; the certified spec was not modified;

**Honest account of the parent's own review.** The parent's pre-freeze self-review asserted "Gap count: 0",
"no placeholders" and full interface consistency. Those three claims were **wrong**: the defects above are
real, several are mechanically unreachable GREENs, and one (PB-1) is systemic. The lanes found them; the
parent then re-derived and confirmed them, including by executing `git mktree` and by extracting the plan's
own code. This closeout records that failure rather than defending the self-review.

---

## 5. Recommendation for the next generation

One **plan-revision generation** is required, scoped to the plan only:

1. replace the flat `create_tree` with a recursive nested-tree builder (PB-1) and add a nested-path test to
   Task 2;
2. correct the predicate-id count to 29 (PB-2) and add the missing `P10` implementation plus `P22`/`P23`/`P24`
   registrations, with `evaluate_p23` covering every row kind (PB-9, PB-11);
3. separate content digests from git object ids throughout `P18b`/`P20` (PB-5) — including a real
   "proven-absent pre-image" arm over the finite tracked-path set;
4. make the synthetic image builder emit `bytes.fromhex(...)` 32-byte digests with a correct `ident_offset`
   and `nSpecialSlots` offset (PB-3);
5. fix the `P13` scan domain to exclude the opaque `CodeDirectory` and include the retained textual
   `identity.json` (PB-6), and give `build_projection` explicit −4/−6 unbound-slot entries;
6. make `S8` extraction/retention fail closed and make the inert transform demonstrably inert (PB-7);
7. filter `P21` to `--diff-filter=MDRT`, write blobs with `-w`, and align `added_paths` (PB-8);
8. make Task 16 genuinely non-executing (shim by absolute path or refuse to run when the destination is not
   verifier-constructed) and keep the script closed-form under `set -u` (PB-10);
9. resolve the interface/enumeration/arithmetic gaps and re-run the three plan-review lanes from a fresh
   freeze (PB-12).

**No remediation was performed in this turn** — the plan is immutable after its freeze, and the governing
instruction forbids post-review fixes.

---

## 6. Owner gate and end state

The plan is a **candidate only**. `PLAN_READY_FOR_OWNER_REVIEW = NO`: the owner must not be asked to approve
this frozen revision, and no execution method (`subagent-driven-development`, `executing-plans`) may be
started from it. Only after a plan-revision generation and a clean three-lane review may the owner review the
actual frozen plan.

```
CERTIFIED_SPEC_CHANGED        NO
DESIGN_RULING_CHANGED         NO
CANONICAL_CONTRACTS_CHANGED   NO
C2_SPEC_CHANGED               NO
REV9_PLAN_CHANGED             NO
RUNTIME_CODE_CHANGED          NO
TEST_CODE_CHANGED             NO
MACOS_SOURCE_CHANGED          NO
CANONICAL_MAIN_CHANGED        NO
PLAN_MODIFIED_AFTER_FREEZE    NO
BUILD_OR_SIGNING_PERFORMED    NO
LIVE_PROBE_EXECUTED           NO
GENERATION_B_EXECUTED         NO
NETWORK_PROVIDER_ACTIVITY     GIT_ORIGIN_SYNC_ONLY
MODEL_DOWNLOAD                NO
DEPENDENCY_INSTALL            NO
PROTECTED_MEDIA_TOUCHED       NO
IMPLEMENTATION_AUTHORIZED     NO
EXECUTION_METHOD_STARTED      NO
SUBAGENT_DRIVEN_DEVELOPMENT_INVOKED   NO
EXECUTING_PLANS_INVOKED       NO
```

```
FORMAL_GATE0_STATE
- maturity            M3_SYNTHETIC_READY
- Stage B             NEEDS_WORK
- C12                 NOT_OBSERVED
- live v3 probe       NOT_EXECUTED
- Stage-B CERTIFIED_CANDIDATE_SHA   none
- promotion           NOT_PROMOTED
```
