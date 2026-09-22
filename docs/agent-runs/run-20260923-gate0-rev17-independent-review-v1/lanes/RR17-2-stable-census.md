# RR17-2 — Independent Adversarial Review: M1R Stable Census / Path Canonicalization

**Lane:** `RR17-2`  
**Role:** `M1R_STABLE_CENSUS_PATH_CANONICALIZATION`  
**Review subject:** `dc861c25600335c5b23fc7b09ea4fec51ef34144`  
**Spec blob:** `6be127319148c38aa8ebcbeb07055eff932e96e4`  
**Ruling blob:** `2aaa56f0e3fc911321a558c36c00787d0e280a6b`  
**Branch:** `review/gate0-rev17-r2-stable-census-v1`  
**Review class:** fresh independent adversarial review, review-only  
**Execution boundary:** no implementation, remediation, profile-freeze measurement, host runtime scan,
venv provisioning, `otool`, `file`, Homebrew, pip, build/sign, Generation B, live Stage B,
provider/model activity, dependency download, protected media, runtime-policy approval or Gate promotion.

Detailed `mach_header_64` field-layout review is explicitly out of scope for this lane and remains owned by
RR17-3. This lane reviews only the M1R native/non-native/unsupported-candidate classification boundary
where it affects the stable census.

## 1. Frozen-base and authority verification

The review branch was created from exactly
`dc861c25600335c5b23fc7b09ea4fec51ef34144`. Before this memo write, an independent GitHub comparison
between the branch and frozen subject reported:

- status: `identical`;
- ahead: `0`;
- behind: `0`;
- changed paths: none;
- merge base: exactly `dc861c25600335c5b23fc7b09ea4fec51ef34144`.

At that exact subject:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to blob `6be127319148c38aa8ebcbeb07055eff932e96e4`;
- `docs/gates/gate0/rulings/2026-09-23-rr16-independent-review-remediation-design-ruling.md`
  resolves to blob `2aaa56f0e3fc911321a558c36c00787d0e280a6b`.

The binding predecessor evidence was independently re-read at its immutable tuples:

- RR16-2:
  `review/gate0-rev16-r2-m1r-runtime-v1@5d91dabf820402e14f4a8a1a5c83a77816af0f45`,
  memo blob `a446bf497d75887ed36c36e1adf28e8c1901a377`;
- RR16 moderator convergence:
  commit `f5655988c093db258006b98090da95fa55c85fd0`,
  blob `32f09a56678c6009d789d0d9590f33e5ee70268a`;
- owner-approved M1R decision:
  commit `e7c3bb00fe6133d709506ab441ea1489bc20eaa8`,
  blob `ccd39d7f31241514e50156a8a68a4d7765d079d2`,
  architecture token `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`.

The Revision-17 author-side closure statement was treated only as a claim to falsify, not as independent
proof.

## 2. Executive disposition

`LANE_VERDICT = BLOCKED`.

Revision 17 materially improves the two RR16-2 surfaces. It now has:

- a closed six-result symlink-resolution classification;
- explicit self/two-link/long-cycle detection;
- fail-closed directory-symlink semantics;
- target-owning cross-root file-symlink semantics;
- project-writer/verifier quiescence;
- two complete namespace censuses with set equality;
- native-classification and native-digest stability;
- explicit permission for unchanged-classification ordinary `NON_NATIVE` content mutation;
- Census-A immutable-byte continuation after Census B;
- transient-only census/path/symlink retention;
- explicit non-atomic-snapshot honesty;
- Domain-P gating on both stable-census PASS and a future owner-pinned profile;
- an honest current `NOT_OBSERVED` baseline.

Two material defects nevertheless prevent independent closure certification:

1. `PATH_CANONICALIZATION_V1` has a finite result vocabulary but no project-owned finite progress/termination
   bound for a resolution whose observed symlink graph keeps changing without repeating a visited pathname.
   Because external/root host mutation is explicitly not excluded, the specification cannot prove that
   every possible resolution attempt reaches one result rather than continuing indefinitely or inheriting a
   host-specific implicit bound.
2. the Census classifier gives contradictory normative treatment to a regular file whose first four bytes
   match no row of `TABLE-MACHO-CONTAINER-SLICE-POLICY`: the M1R-specific rule says `NON_NATIVE`, while
   the closed container policy says any unlisted encoding is `REJECT_UNSUPPORTED`. That makes ordinary
   non-native classification non-single-valued.

Neither defect requires a new owner architecture choice. Both are specification-closure defects inside the
already selected M1R architecture.

## 3. Findings

### RR17-2-F01 — total result partition does not prove total resolver termination

- **finding_id:** `RR17-2-F01`
- **class:** `MATERIAL_BLOCKER`
- **challenged claim:** Revision 17 closes `RR16-2-F01` by making
  `PATH_CANONICALIZATION_V1` total for every resolution attempt and independent of host retry/ELOOP
  behavior.
- **exact evidence:**
  - §12.2.1 defines a per-resolution visited set and says a repeated symlink pathname becomes
    `SYMLINK_CYCLE`;
  - the result partition is
    `SYMLINK_CYCLE`, `DANGLING`, `CANONICALIZATION_FAILURE`,
    `RESOLVED_REGULAR_FILE`, `RESOLVED_DIRECTORY`,
    `RESOLVED_UNSUPPORTED_OBJECT`;
  - `CANONICALIZATION_FAILURE` includes an unstable/inconsistent observation and any other inability to
    produce exactly one target;
  - the same section explicitly refuses to claim that an external/root host writer cannot mutate the roots;
  - the Tier-1 matrix exercises self-cycle, two-link cycle, a longer repeated-path cycle, dangling,
    permission/I/O failure and resolved targets, but it does not establish a project-owned maximum
    resolution-observation/hop budget or another finite progress measure for a changing graph;
  - §16.6 nevertheless describes the policy as a “total finite result partition”.
- **adversarial construction:** during one resolver invocation, an external/root actor outside the
  project-writer quiescence guarantee changes the observed symlink chain so that each successful hop
  reaches a valid symlink pathname identity not yet in the invocation's visited set. No observed hop is
  dangling, no pathname repeats, and no individual read need report an I/O/permission error. The project
  text contains no finite project-owned progress bound that forces this execution to emit
  `CANONICALIZATION_FAILURE`. Any practical termination then risks depending on an implicit host pathname,
  symlink-hop, retry or library limit that the design explicitly does not own.
- **consequence:** the six categories are a finite **codomain**, but the resolver is not proved to be a
  total terminating function over every permitted observation history. A pathological changing-root case
  may hang rather than fail closed. Therefore `PATH_CANONICALIZATION_TOTAL=NO`, and the full claimed
  closure of `RR16-2-F01` cannot be independently certified.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. The moderator already
  required total project-owned termination semantics; no new Option-A/A2R/M1R choice or C² amendment is
  implicated. This review does not prescribe or implement the repair.

### RR17-2-F02 — M1R NON_NATIVE classification conflicts with the closed container-policy default

- **finding_id:** `RR17-2-F02`
- **class:** `MATERIAL_BLOCKER`
- **challenged claim:** Census A/B native classification is single-valued and ordinary pure-Python/data
  content can remain `NON_NATIVE` while supported-looking malformed Mach-O candidates fail closed.
- **exact evidence:**
  - §12.2.1 says, specifically for M1R census recognition, that raw first-four bytes matching **no** row of
    `TABLE-MACHO-CONTAINER-SLICE-POLICY` are `NON_NATIVE`;
  - the same paragraph says a listed `REJECT_UNSUPPORTED` magic is
    `UNSUPPORTED_MACHO_CANDIDATE`, while a listed `SUPPORTED` magic with invalid/truncated project
    grammar is also `UNSUPPORTED_MACHO_CANDIDATE`;
  - §12.2.2 opens the supposedly common closed container/slice policy by stating that the first four bytes
    are classified against the table and that **any unlisted encoding is
    `REJECT_UNSUPPORTED`**;
  - Census A says every ordinary regular file is inspected under the one common container/slice/header
    recognition law;
  - the owner-approved M1R decision explicitly excludes pure-Python files, data, metadata and caches from
    the native closure rather than treating their ordinary bytes as an unsupported native candidate.
- **adversarial construction:** place an ordinary regular data/Python file beneath an authorized root whose
  first four bytes are not one of the eight table rows—for example ASCII `from` or a ZIP-like
  `50 4b 03 04` prefix. A literal implementation of the M1R-specific §12.2.1 rule classifies it
  `NON_NATIVE`. A literal implementation of §12.2.2's default classifies the same unlisted first-four-byte
  encoding `REJECT_UNSUPPORTED`, which under the census protocol prevents successful capture.
- **consequence:** two implementations following different normative sentences can disagree on the same
  ordinary file. This breaks the claimed single-valued `NON_NATIVE` / unsupported-candidate boundary,
  undermines Census-A/B classification stability, and conflicts with M1R's deliberate exclusion of
  ordinary non-native file contents from permission-shaping native integrity. A supported listed
  `MH_MAGIC_64` candidate with malformed/truncated project grammar is unambiguously fail-closed; the
  blocker is the **unlisted ordinary-byte default**, not the detailed RR17-3 header grammar.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. The owner decision already
  fixes the architectural intent that ordinary non-Mach-O Python/data files are outside M1R, while known
  unsupported/supported-but-invalid Mach-O candidates fail. No new owner architecture decision is needed.
  This review does not prescribe or implement the repair.

## 4. Adversarial target-by-target result

### Target A — PATH_CANONICALIZATION_V1 totality

**NOT CLOSED.** The result vocabulary is closed and ordinary static self/A→B→A/A→B→C→A cycles, dangling
targets, missing intermediate components, permission/I/O failures, invalid/non-lossless paths, unsupported
objects, valid regular targets and valid directory targets all have explicit outcomes.

`RR17-2-F01` remains because a finite result partition does not itself provide a finite progress argument
for every allowed observation history when external/root mutation is explicitly outside project-writer
quiescence.

### Target B — symlink visited identity

**CLOSED for the specified stable-graph alias cases.** The visited key is the symlink pathname formed from
the already-resolved parent plus encountered entry name; relative targets are anchored to the containing
directory; no Unicode normalization/case folding occurs. Under a stable observed namespace, reaching the
same canonical symlink through lexical aliases cannot create a second canonical pathname identity merely
because the lexical spelling differs.

No separate finding is raised for `.`, `..`, repeated separators, relative hops or a cycle crossing
the two roots. The already-resolved-parent identity rule plus the canonical-target requirement keeps those
cases subordinate to one canonical pathname identity. This conclusion does not cure `RR17-2-F01`'s
termination gap under a continually changing observation history.

### Target C — directory symlink

**CLOSED.** Any successfully resolved directory symlink produces `RESOLVED_DIRECTORY`, fails P25 and is
never traversed. The rule does not distinguish same-root, cross-root or outside-root directory targets; all
fail before recursion. A simple cycle encountered while resolving components yields `SYMLINK_CYCLE` and
also fails.

### Target D — file symlink

**CLOSED after successful resolver termination.** A resolved regular-file alias outside both roots fails;
a target inside exactly one root is classified under the target-owning scope; a target appearing to belong
to both roots fails; alias pathnames remain namespace rows but never create a second native-manifest row;
direct discovery and repeated aliases collapse to one canonical native target subject.

A symlink retarget between censuses changes raw target bytes and/or canonical target identity and therefore
fails namespace equality.

### Target E — exhaustive Census A population

**CLOSED as a complete project-defined traversal when it terminates.** Census A recursively enumerates
every pathname entry under every real directory in both bounded roots, including hidden/deep/nonstandard
locations; only real directories recurse; suffix/package/site-packages/prior-manifest pruning is forbidden;
unsupported filesystem objects fail.

An insertion into a directory already enumerated by Census A but remaining present for Census B causes a
namespace-set difference. An insertion removed again before Census B is explicitly outside the observation
claim; the specification does not pretend Census A is atomic.

The termination qualification is `RR17-2-F01`, not a resurrection of RR16-2-F02's original
single-census population omission.

### Target F — namespace row definition

**CLOSED for successful censuses.** The row carries exactly scope, canonical root-relative lossless UTF-8
pathname bytes, entry kind, and—only for symlinks—raw target bytes, canonicalization result and successful
canonical target identity. Unsupported kinds prevent a successful census. Row identity is a set, so
enumeration order does not contribute identity.

Regular-file native/non-native classification is intentionally not a namespace-row field; it is checked by
the additional Census-A/B classification/digest obligations. The material ambiguity is therefore recorded
separately as `RR17-2-F02`, not as a namespace-row-field ambiguity.

### Target G — project-writer quiescence

**CLOSED.** From before Census A until Census B and required comparisons complete:

- producer, build adapter and runtime/config project surfaces must have no write capability to either root;
- the verifier must not mutate either root;
- inability to establish that state fails before successful capture.

The design explicitly does **not** claim arbitrary external/root writers are impossible and authorizes no
permission, ownership, mount, lock, provisioning or installation mutation. That is the intended guarantee.

### Target H — Census A/B set equality

**CLOSED.** Exact namespace-set equality is order-independent. Persistent insertion, deletion, rename,
regular↔directory, regular↔symlink, symlink↔regular, symlink-target change and scope relocation all change a
row or row set and fail. A mutation that occurs and is fully restored between the two complete observations
is explicitly not claimed observed.

### Target I — native-byte stability

**CLOSED.** Every Census-A native canonical subject must again be native in Census B and must have the same
SHA-256 as its retained Census-A immutable image. Native→non-native and native-byte mutation fail.

Moving a native member to another pathname changes the namespace/profile path and fails if visible.
A same-digest object at a different pathname is not the same canonical pathname subject. A replacement at
the same canonical pathname with exactly the same bytes is intentionally indistinguishable under the
owner-approved path+content identity model; no inode identity was selected.

### Target J — NON_NATIVE semantics

**NOT CLOSED.** `RR17-2-F02` makes the ordinary-unlisted-prefix boundary non-single-valued.

Once a file is unambiguously classified `NON_NATIVE` in both censuses, content-only mutation is expressly
allowed and consistent with M1R's permission-shaping scope. `NON_NATIVE → NATIVE_MEMBER` and
`NATIVE_MEMBER → NON_NATIVE` expressly fail.

### Target K — unsupported Mach-O candidate

**NOT FULLY CLOSED at the classifier boundary.** A listed supported magic whose governed structure is
truncated/malformed is explicitly `UNSUPPORTED_MACHO_CANDIDATE` and cannot degrade to `NON_NATIVE`.
A listed `REJECT_UNSUPPORTED` magic also fails.

The unresolved point is `RR17-2-F02`: the project contains inconsistent defaults for bytes whose first
four octets are not listed at all. Detailed header-field correctness is not reviewed here.

### Target L — stable capture semantics

**CLOSED.** Successful capture is defined exactly as:

`CENSUS_A_NAMESPACE_ROWS == CENSUS_B_NAMESPACE_ROWS`

plus required native classification/digest equalities. The text expressly calls this a project-defined
logical stable-census event and expressly refuses an atomic historical-snapshot claim. It also says a
mutation fully restored between observations is not claimed observed.

### Target M — post-census mutation

**CLOSED.** Python Domain-P source hashing, parsing, load-command extraction and materialization remain
bound to the retained Census-A immutable native image that survived Census-B validation. The Census-B read
is comparison evidence only and may not replace the Census-A image. A later host mutation cannot alter the
already-derived inventory/materialized bytes, and the specification does not claim mutable roots remain
unchanged forever.

### Target N — retention / privacy

**CLOSED.** Census-A/B namespace rows, raw symlink targets, absolute Python roots, traversal state and
ordinary non-native content are transient only. They create no new DAG node, P19 class or durable census
artifact. Census-A native images are transient derivation material and are discarded under the existing
retention law after lawful materialization. No new P19 class or P20 retention mode is introduced.

### Target O — Domain P

**THE AUTHORITY RULE ITSELF IS CLOSED, BUT OVERALL DOMAIN-P CLOSURE IS NOT CERTIFIABLE.** Stable census
alone never grants membership. Future event-time Domain-P membership requires both:

1. `PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1 = PASS`; and
2. exact equality to a future separately owner-pinned
   `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` profile.

The current baseline is `NOT_OBSERVED`, so Generation B remains blocked. However the upstream M1R
classification needed to establish the stable census is not single-valued under `RR17-2-F02`; therefore
the lane's aggregate `DOMAIN_P_CLOSED` status is `NO`.

### Target P — producer non-selection

**CLOSED.** Producer/config/runtime surfaces do not select roots, census rows, symlink result, native
classification, baseline digest/count, stable-census result, parser policy, family assignment or Domain-P
membership. S3/S4 remain locator/echo surfaces only. Project-writer quiescence prevents project-owned
population mutation during capture; a future owner-pinned profile remains separately required.

## 5. RR16-2 finding closure assessment

### RR16-2-F01

**NOT independently closed.**

Revision 17 fixes the original simple-cycle omission and owns explicit result categories, but
`RR17-2-F01` shows that total result vocabulary is not yet equivalent to total terminating resolver
semantics over every permitted observation history.

### RR16-2-F02

**The original population-race defect is substantially closed, but the successor stable-census contract
is not independently certifiable as a whole.**

The two-census namespace protocol correctly detects persistent population drift visible to its two complete
observations and does not overclaim atomicity. `RR17-2-F02`, however, leaves the regular-file
native/non-native classification feeding those censuses normatively non-single-valued. Thus the
Revision-17 “closed in candidate” claim cannot be certified by this lane.

## 6. M1R fidelity, baseline and authorization

The major M1R architecture choices remain recognizable:

- permission-shaping native closure, not full Python supply-chain attestation;
- exactly two bounded Python roots;
- path+content native profile identity rather than inode identity;
- ordinary pure-Python/data content outside native integrity;
- exact later owner-pinned profile prerequisite;
- coherent FFmpeg/FFprobe authority preserved;
- Domain-P profile membership, not lexical containment;
- no host-wide scan;
- transient census/native source images;
- current baseline `NOT_OBSERVED`;
- later profile-freeze measurement separately authorized;
- later owner pinning separately required.

Nevertheless `OWNER_DECISION_FIDELITY = NO` for closure certification because:

- `RR17-2-F01` prevents a complete project-owned termination proof for the selected deterministic bounded
  scan under the specification's own external-mutation model; and
- `RR17-2-F02` permits a literal reading that rejects ordinary unlisted-prefix Python/data files that the
  M1R owner decision deliberately places outside native closure.

No new owner architecture decision is required to resolve either finding.

The baseline remains honestly:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

and:

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

No synthetic fixture is treated as MEASURED event evidence.

## 7. Negative execution ledger

No implementation or remediation was performed. Specifically:

- profile-freeze measurement: **NO**;
- host runtime scan: **NO**;
- venv provisioning: **NO**;
- `otool`: **NO**;
- `/usr/bin/file`: **NO**;
- Homebrew query: **NO**;
- pip operation: **NO**;
- dependency install/download: **NO**;
- build/sign: **NO**;
- Generation B: **NO**;
- live Stage B: **NO**;
- provider/model activity: **NO**;
- protected media: **NO**;
- runtime-policy approval: **NO**;
- Gate promotion: **NO**;
- spec mutation: **NO**;
- ruling mutation: **NO**;
- plan mutation: **NO**.

## 8. Lane disposition

```
LANE=RR17-2
ROLE=M1R_STABLE_CENSUS_PATH_CANONICALIZATION
REVIEW_SUBJECT_SHA=dc861c25600335c5b23fc7b09ea4fec51ef34144
REVIEW_SUBJECT_BLOB=6be127319148c38aa8ebcbeb07055eff932e96e4
BRANCH=review/gate0-rev17-r2-stable-census-v1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=RR17-2-F01,RR17-2-F02
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
PATH_CANONICALIZATION_TOTAL=NO
SYMLINK_CYCLE_CLOSED=YES
DIRECTORY_SYMLINK_CLOSED=YES
FILE_SYMLINK_SCOPE_CLOSED=YES
PROJECT_WRITER_QUIESCENCE_CLOSED=YES
CENSUS_A_EXHAUSTIVE=YES
NAMESPACE_ROW_GRAMMAR_CLOSED=YES
CENSUS_AB_EQUALITY_CLOSED=YES
NATIVE_BYTE_STABILITY_CLOSED=YES
NON_NATIVE_SEMANTICS_CLOSED=NO
UNSUPPORTED_MACHO_CLASSIFICATION_CLOSED=NO
POST_CENSUS_IMMUTABLE_IMAGE_BINDING_CLOSED=YES
PRIVACY_RETENTION_CLOSED=YES
DOMAIN_P_CLOSED=NO
PRODUCER_NONSELECTION_CLOSED=YES
BASELINE_NOT_OBSERVED_HONEST=YES
OWNER_DECISION_FIDELITY=NO
MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-2-stable-census.md
MEMO_COMMIT=<filled-by-terminal-handoff>
MEMO_BLOB=<filled-by-terminal-handoff>
CHANGED_PATHS=docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-2-stable-census.md
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
VENV_PROVISIONING_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
