# RR14-2 — Independent Adversarial Review: M1R Runtime Eligibility, S4, Domain P/H

**Lane:** `RR14-2`  
**Role:** `M1R_RUNTIME_ELIGIBILITY_S4_DOMAIN`  
**Review subject:** `0d7e093d3651ed6d8ea1ac241291c5e964792d35`  
**Spec blob:** `71f20ebc9a20992396cd508d1ae555d991096b55`  
**Ruling blob:** `1d7ec387334edd8878aef887d75233bb7456586e`  
**Branch:** `review/gate0-rev14-r2-m1r-runtime-v1`  
**Review class:** independent, adversarial, review-only  
**Execution boundary:** no implementation, remediation, profile-freeze measurement, host runtime scan, `otool`, `file`, Homebrew, pip, build/sign, Generation B, live Stage B, provider/model activity, dependency download, or protected media.

## 1. Base and authority verification

The review branch was created from exactly
`0d7e093d3651ed6d8ea1ac241291c5e964792d35`.

At that exact frozen subject:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to blob `71f20ebc9a20992396cd508d1ae555d991096b55`;
- `docs/gates/gate0/rulings/2026-09-22-rr13-m1r-runtime-closure-remediation-design-ruling.md`
  resolves to blob `1d7ec387334edd8878aef887d75233bb7456586e`.

The separately pinned M1R owner decision resolves at:

- commit `e7c3bb00fe6133d709506ab441ea1489bc20eaa8`;
- path `docs/agent-runs/run-20260922-gate0-rev13-independent-review-v1/owner-approved-m1r-runtime-closure-decision.md`;
- blob `ccd39d7f31241514e50156a8a68a4d7765d079d2`.

The predecessor RR13-3 memo resolves at commit
`29d89a7cafcf651d737931eb71b87eb9a13b0531`, blob
`1740e438a748874f84c75fb1e05d26de64899cbb`.

No author-side statement was treated as independent proof.

## 2. Executive disposition

`LANE_VERDICT = BLOCKED`.

Revision 14 materially improves Revision 13. The Python base-runtime formula-domain rule, canonical
FFmpeg/ffprobe same-keg rule, exact native-closure binary serialization, honest
`NOT_OBSERVED` baseline state, lock-versus-closure separation, Domain H reachability rule, and most
producer non-selection rules are mechanically stronger and internally coherent.

Four material specification-closure defects remain:

1. run-scoped venv eligibility contains an undefined load-bearing predicate — “the verifier controls it as
   this generation's bounded run-scoped runtime root” — with no mechanical generation-binding/acquisition
   rule;
2. the native-closure scan never normatively defines exhaustive recursive enumeration of the two roots,
   so the claimed insertion/removal sensitivity is not implementation-single-valued;
3. file-symlink canonicalization across the two authorized roots has no unique scope-tag/root-relative-row
   rule, including the ordinary construction where a venv Python entrypoint resolves into the base root;
4. the supposedly closed S4 A2R/M1R schema forbids only extra **security-relevant** keys, whereas the M1R
   owner decision requires extra fields to fail; “security-relevant” itself has no closed classifier.

These are specification defects within the already selected M1R architecture. They do not require
reopening whether M1R should have been selected.

## 3. Findings

### RR14-2-F01

- **finding_id:** `RR14-2-F01`
- **class:** `MATERIAL_SPECIFICATION_CLOSURE`
- **challenged claim:** run-scoped venv eligibility is mechanical enough to distinguish an eligible future
  bounded runtime from a merely similar or producer-nominated directory without making the absolute path
  authority.
- **exact evidence:** §12.2.1 states that a candidate `RUN_SCOPED_VENV` is eligible when, among other
  conditions, “the verifier controls it as this generation's bounded run-scoped runtime root.” That phrase
  occurs as the only normative control/binding criterion for the venv. The same section correctly requires
  the entrypoint to canonicalize to the frozen base interpreter, binds the exact lock, requires future
  profile equality, and says the absolute path grants no authority. The Tier-1 matrix tests a synthetic
  “verifier-controlled” venv, historical-path reuse, wrong interpreter, and wrong lock, but does not define
  or falsify what makes a root verifier-controlled for this generation.
- **adversarial construction:** prepare two different directories whose Python entrypoints both resolve to
  the exact frozen base interpreter and whose native closures both match a future owner-pinned profile.
  One is genuinely established for the current bounded generation; the other is an arbitrary pre-existing
  or copied directory supplied as a locator. Because no generation-derived handle, acquisition rule,
  ownership transition, or equivalent mechanical predicate distinguishes them, two implementations can
  disagree about whether the second satisfies “verifier controls it” while satisfying every other written
  condition.
- **consequence:** run-scoped venv eligibility is not single-valued. The absolute path is correctly
  non-authoritative, but no replacement mechanical generation-binding criterion exists. Producer/runtime
  nomination can therefore influence which otherwise profile-matching venv is treated as the governed
  subject, contrary to the stronger producer-nonselection claim.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. The owner already selected
  verifier-controlled run-scoped eligibility; closing how that predicate is established is a specification
  closure task, not a new architecture selection.

### RR14-2-F02

- **finding_id:** `RR14-2-F02`
- **class:** `MATERIAL_SPECIFICATION_CLOSURE`
- **challenged claim:** `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` membership is a complete deterministic set
  whose insertion/removal/mutation/relocation necessarily changes the profile.
- **exact evidence:** §12.2.1 says enumeration “MUST remain inside” the two authorized roots and then
  defines membership “for each encountered candidate.” It states that directory symlinks are not traversed
  to enlarge a root and gives candidate classification rules. It never states the complete traversal set:
  there is no normative requirement to recursively enumerate every non-symlink directory entry and inspect
  every regular-file/file-symlink candidate beneath both roots, nor an equivalent finite enumeration
  algorithm. The Tier-1 matrix exercises nonstandard suffixes and a directory-symlink escape, but has no
  nested-package/hidden/native-object completeness falsifier.
- **adversarial construction:** put a valid supported native Mach-O object in a previously unenumerated
  nested package directory under the eligible venv. Implementation A recursively visits all descendants
  and includes it. Implementation B visits only a fixed set of known runtime/library directories while
  remaining entirely inside the authorized roots and applying all stated rules to every candidate it does
  encounter. The current text supplies no mechanical traversal rule that makes B fail before comparing a
  profile.
- **consequence:** the row set can differ before the otherwise excellent canonical serializer runs.
  Therefore insertion/removal sensitivity and Domain-P exact membership are not fully guaranteed by the
  specification, and a future profile-freeze implementation would have to invent traversal semantics.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. The owner already required
  a deterministic bounded scan of the two roots; making that scan exhaustive and mechanically finite does
  not require a new owner architecture choice.

### RR14-2-F03

- **finding_id:** `RR14-2-F03`
- **class:** `MATERIAL_SPECIFICATION_CLOSURE`
- **challenged claim:** every admitted native object has one canonical scope tag and one canonical
  root-relative path, including file-symlink and cross-root cases.
- **exact evidence:** §12.2.1 requires canonicalization before domain membership, excludes only
  **directory** symlink traversal, admits a member when the canonical regular file is inside the authorized
  roots, and then requires exactly one row with scope tag `BASE_RUNTIME` or `RUN_SCOPED_VENV` plus a
  canonical root-relative path. No rule says what to do when an entry encountered while enumerating one
  root canonicalizes into the other authorized root. The required venv entrypoint itself is defined by
  canonicalization to the frozen base-interpreter subject, making this cross-root shape a first-class
  construction rather than a purely exotic case.
- **adversarial construction:** inside `RUN_SCOPED_VENV`, use a file symlink whose canonical target is a
  supported native Mach-O regular file under `PYTHON_BASE_RUNTIME_ROOT_V1` — most sharply,
  `RUN_SCOPED_VENV/bin/python` resolving to the frozen base interpreter. One implementation may skip the
  symlink as outside the originating venv root; another may reclassify it as `BASE_RUNTIME`; another may
  attempt a `RUN_SCOPED_VENV` row even though the canonical target has no venv-root-relative canonical
  path. If the base scan also sees the target, duplicate-object treatment is likewise not normatively
  settled by the “duplicate canonical rows” rule because scope assignment is the unresolved step.
- **consequence:** closure membership and canonical row identity are not single-valued for a permitted
  construction. The binary serialization format is deterministic only after this unresolved row-set/scope
  decision.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. This is a path/member
  classification rule inside the selected bounded-scan model.

### RR14-2-F04

- **finding_id:** `RR14-2-F04`
- **class:** `MATERIAL_OWNER_FIDELITY_AND_SCHEMA_CLOSURE`
- **challenged claim:** `TABLE-S4-A2R-M1R-ECHO-SCHEMA` is a closed schema that closes
  `RR13-3-F01` exactly as required by the M1R owner decision.
- **exact evidence:** the M1R owner decision §13 requires “one closed required S4 A2R/M1R echo schema” and
  states: “Missing, extra, wrong-type or conflicting required echo fields fail.” Revision 14 §7.4 instead
  says “No additional **security-relevant** key is permitted,” and its failure sentence and Tier-1 matrix
  likewise test an “extra security-relevant field.” No closed classifier defines which undeclared keys are
  security-relevant.
- **adversarial construction:** add an undeclared key such as `note`, or a duplicate logical alias whose
  security relevance is disputed, to `S4.a2r_m1r_echo` while keeping every declared field exact. A strict
  implementation rejects every undeclared key because the owner ordered a closed schema; another accepts
  the key as non-security-relevant under the Revision-14 wording. Both can claim to implement the literal
  Revision-14 rule.
- **consequence:** the S4 object does not have an exact mechanically closed key set, and Revision 14 weakens
  the owner-approved successor requirement. The predecessor `RR13-3-F01` is therefore not fully closed.
  Echoes remain non-authoritative, so this does not by itself create seed authority, but the required
  schema-completeness invariant fails.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. The owner already decided
  the exact direction: a closed schema in which extra fields fail. No architecture reconsideration is
  required.

## 4. Target-by-target adversarial results

### Target A — Python base root

**CLOSED for the resolved subject.** Canonical realpath plus path-component-bounded
`/opt/homebrew/Cellar/python@3.14/<versioned-keg>/...`, exact formula lineage, exact version,
native arm64, and exact executable digest reject wrong formula, `python@3.14-evil`, outside copies,
outside-resolving symlinks, wrong bytes and malformed roots. For one exact canonical resolved interpreter
subject, the containing versioned-keg root is single-valued. The design intentionally does not fabricate a
historical keg-id.

### Target B — run-scoped venv eligibility

**NOT CLOSED.** Historical Stage-A path authority, wrong base interpreter, wrapper/script entrypoint,
wrong lock and missing M1R baseline are correctly rejected. Absolute path is correctly not authority.
`RR14-2-F01` remains because “verifier controls it as this generation's ... root” is not mechanically
defined. A copied path is therefore neither accepted nor rejected by a complete generation-binding rule.

### Target C — native closure membership

**NOT CLOSED.** Byte-based Mach-O recognition, nonstandard suffix handling, non-Mach-O `.so` handling,
fat/universal parsing, root escape, mutation and canonical row hashing are strong. `RR14-2-F02` leaves
the complete traversal/member candidate set underspecified, and `RR14-2-F03` leaves cross-root
file-symlink scope assignment underspecified.

Hardlink aliases do not create a content-identity escape under the written row model: distinct canonical
paths would alter the manifest if both are enumerated. But that observation does not cure scan-completeness
or cross-root-scope ambiguity.

### Target D — manifest serialization

**CLOSED conditional on the canonical row set.** Revision 14 fixes exact binary bytes: format-token UTF-8
plus NUL, uint64 big-endian count, length-prefixed UTF-8 scope/path, raw 32-byte SHA-256, bytewise sorting,
duplicate-row rejection and overflow rejection. There is no delimiter, escaping, line-ending or terminal
newline ambiguity. Empty row-set serialization is also byte-defined. The blockers are upstream membership
and scope derivation, not the serializer itself.

### Target E — current baseline state

**CLOSED / honest.** The frozen subject explicitly preserves
`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED` and
`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`. The S4 schema forbids baseline
digest/count keys in the current state, including null, empty, zero or synthetic placeholders. Synthetic
Tier-1 fixture profiles are expressly test-only and non-authoritative. No current measured M1R baseline is
claimed.

### Target F — lock versus closure

**CLOSED.** The lock is package-policy input; the M1R profile is the measured installed
permission-shaping native surface. The specification explicitly states that neither proves the other and
neither constitutes full Python software-supply-chain integrity. Pure-Python/data integrity is deliberately
outside M1R.

### Target G — FFmpeg / FFprobe keg identity

**CLOSED for pair coherence.** After realpath, exact structural paths require one shared
`/opt/homebrew/Cellar/ffmpeg/<keg-id>` and exact A2R version/arm64/executable digests. Different roots,
wrong formula domains, extra path components, outside copies, outside hardlinks/locators, wrong digests and
split pairs fail. `/opt/homebrew/opt/ffmpeg` is a locator only and cannot by itself update authority.

No historical exact keg-id is inferred; that is consistent with the M1R owner decision.

### Target H — S4 closed schema

**NOT CLOSED.** Required fields, types, conditional baseline state and verifier-conflict rules are strong,
and echoes remain non-authoritative. `RR14-2-F04` prevents exact closed-key-set fidelity because only
extra “security-relevant” fields are prohibited.

### Target I — Domain P / Domain H

**Domain P: NOT CLOSED.** It correctly rejects lexical-prefix authority and requires exact M1R profile
membership, but exact membership inherits `RR14-2-F02` and `RR14-2-F03`. Baseline absence also
correctly means no current Generation-B Domain-P authority.

**Domain H: CLOSED.** Canonical event-time location beneath `/opt/homebrew/Cellar` is necessary but not
sufficient; lawful graph reachability is also mandatory. Arbitrary Cellar files, enumeration and
outside-canonicalized targets do not gain authority. An outside locator may resolve into Domain H only if
its canonical target and graph reachability independently satisfy the rule.

A Python native object with an external dylib does not extend Domain P: the target must independently
qualify under Domain H or system-domain rules.

### Target J — producer non-selectability

**NOT FULLY CLOSED.** The producer cannot change A2R constants, M1R baseline, dependency membership/list
population, family/order, optional seed registry, parser policy, FFmpeg pair identity or authority by
self-consistent S3/S4 echoes. Runtime/config optional-seed insertion is explicitly rejected.

However `RR14-2-F01` leaves the run-scoped-vm/venv governance predicate non-mechanical. Because the
specification has no concrete verifier-generation binding for that root, producer/runtime nomination of an
otherwise profile-matching alternate venv cannot be shown to fail independently of producer consistency.

## 5. Predecessor finding closure

| Predecessor finding | Revision-14 result |
|---|---|
| `RR13-3-AD-01` | **OWNER ARCHITECTURE CHOICE RESOLVED, SUCCESSOR ENCODING STILL BLOCKED** — M1R defines the permission-shaping native closure rather than full runtime-tree integrity, but `RR14-2-F01`–`F03` leave eligibility/member mechanics incomplete. |
| `RR13-3-AD-02` | **CLOSED** — `HOMEBREW_FFMPEG_KEG_ROOT_V1` makes pair coherence mechanical at event time with same-keg structural paths plus frozen binary identities. |
| `RR13-3-F01` | **NOT FULLY CLOSED** — `RR14-2-F04`; the field inventory is present, but the extra-field rejection rule is weaker than the owner-approved closed-schema requirement. |

No finding in this lane requires reopening M1R selection.

## 6. Evidence-state and authorization conclusions

The frozen subject does **not** authorize implementation, remediation, profile-freeze measurement,
runtime policy, build/sign, Generation B, live Stage B, provider/model activity, dependency download,
protected media or Gate promotion.

No host/runtime evidence was generated by this review. No synthetic fixture was upgraded into measured
host evidence. No baseline digest/member count was inferred from the lock or historical Stage-A evidence.

## 7. Lane disposition

- `BASE_VERIFIED = YES`
- `LANE_VERDICT = BLOCKED`
- material findings: `RR14-2-F01,RR14-2-F02,RR14-2-F03,RR14-2-F04`
- architecture-decision findings: `NONE`
- nonblocking findings: `NONE`

The defects are bounded specification-closure issues inside the selected M1R direction. This lane performs
no remediation.
