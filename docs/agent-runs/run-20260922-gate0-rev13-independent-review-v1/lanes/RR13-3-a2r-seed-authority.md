# RR13-3 — Independent Adversarial Review: A2R Frozen Seed Authority

**Lane:** `RR13-3`  
**Role:** `A2R_FROZEN_SEED_AUTHORITY`  
**Review subject:** `7360cfb98c619eb21850405c3da613906a595c0a`  
**Spec blob:** `5c9749a591640bdbb7fe5966b1724621a25f883c`  
**Ruling blob:** `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`  
**Branch:** `review/gate0-rev13-r3-a2r-seed-authority-v1`  
**Review class:** independent, adversarial, review-only  
**Execution boundary:** no implementation, remediation, host execution, Homebrew/pip query/install, build/sign, Generation B, live Stage B, provider/model activity, or protected media.

## 1. Base and authority verification

The frozen subject commit resolves exactly as `7360cfb98c619eb21850405c3da613906a595c0a`.

At that exact subject:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to Git blob `5c9749a591640bdbb7fe5966b1724621a25f883c`.
- `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`
  resolves to Git blob `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`.

The separately pinned A2R owner decision resolves at:

- commit `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd`;
- path `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md`;
- blob `591c525ce8d517d8d44e2fa9f8803a19167c2102`.

The pinned profile evidence also resolves to the required blobs:

- Python runtime amendment: `5e60d34573df4def3b1603c9c3bcbee5737a34d8`;
- runtime receipt: `74a837a2aa70b1d563681157c327800057a83893`;
- Stage-A feasibility receipt: `8718c4a1739f4f15cef6fe815f997a267c08d11c`;
- Stage-A continuation ledger: `09e4853ca2d96e6bd3fe35535c377697fbd37257`.

The review did not execute the pinned runtime or recompute host/runtime state. Historical Stage-A measurements are treated only as the evidence basis for freezing A2R, not as proof of a future Generation-B instance.

## 2. Executive disposition

`LANE_VERDICT = NEEDS_ARCHITECTURE_DECISION`.

Revision 13 successfully removes producer/caller authority over seed selection at the declarative level: exact Python executable/lock constants and exact FFmpeg/FFprobe version/architecture/digests are verifier-side requirements; S3/S4 cannot make an alternate seed eligible; profile drift requires a later owner-approved revision; native architecture is arm64-only; Domain H requires canonical Cellar location plus lawful graph reachability; and historical Stage-A evidence is not promoted into future runtime evidence.

The lane nevertheless does **not** close A2R completely. Two owner-level concepts remain non-mechanical and therefore cannot be implemented without choosing additional semantics:

1. what exact event-time Python **runtime closure attributable to the frozen interpreter/lock** means and how its membership/identity is proved;
2. what exact **FFmpeg/FFprobe installation subject/root** means and how pair coherence is derived.

A third specification blocker exists below architecture level: S4 has no closed, required A2R echo schema, so omission of an A2R echo field is not independently guaranteed to fail.

## 3. Findings

### RR13-3-AD-01

- **finding_id:** `RR13-3-AD-01`
- **class:** `ARCHITECTURE_DECISION / MATERIAL`
- **challenged claim:** Revision 13 defines sufficient independent event-time evidence that the actual Generation-B Python/runtime closure instantiates the frozen A2R profile, including Homebrew `python@3.14` lineage and an exact installed runtime closure attributable to the frozen lock.
- **exact evidence:** The owner decision §6 requires exact CPython 3.14.7, native arm64, Homebrew `python@3.14` lineage, exact executable digest, exact lock path/digest, and an “exact event-time runtime closure” attributable to that profile. Revision 13 §7.4 repeats those conditions. §12.2.1 again requires the same complete profile, while `TABLE-TIER1-ADVERSARIAL-MATRIX` only states that an ambiguous runtime closure must fail. No section defines the closure’s exact member set, an event-time content identity for installed distributions/files, a deterministic rule proving installed bytes correspond to the lock artifacts, or a mechanical provenance rule that distinguishes the frozen Homebrew lineage from an unrelated copy of identical interpreter bytes.
- **adversarial construction:** Start from an interpreter with the exact required version, native arm64, exact executable SHA-256 and the exact lock file bytes. After installation, mutate one installed pure-Python module, package metadata file, extension companion resource, or other runtime member while leaving the interpreter executable and lock unchanged. Alternatively, copy the exact interpreter bytes to an unrelated path and present matching version/architecture labels. The specification requires the true closure/lineage to matter, but it supplies no single-valued event-time algorithm that decides the closure membership/content or independently proves the Homebrew lineage for that subject.
- **consequence:** The lock identity is frozen, but the installed runtime closure identity is not mechanically bound to it. “Correct lock file bytes but mutated runtime afterward” has no fully specified accept/reject procedure. A future implementation would have to invent what counts as the closure and what evidence proves attribution. Domain P inherits the same ambiguity because its membership is defined as being inside that exact eligible runtime closure. This also prevents a conclusive distinction between a legitimate new run-scoped runtime root and a merely similar or copied tree.
- **repair-authority assessment:** **owner architecture decision required.** The unresolved choice changes the admission set and evidence semantics: e.g. what files/distributions constitute the closure, what content/provenance identities are normative, and what proves lineage/lock attribution. Revision 13 cannot safely select one of several materially different interpretations while claiming merely to encode the already-approved A2R wording.

### RR13-3-AD-02

- **finding_id:** `RR13-3-AD-02`
- **class:** `ARCHITECTURE_DECISION / MATERIAL`
- **challenged claim:** “same exact version-specific native FFmpeg toolchain installation subject/root” is single-valued and mechanically testable.
- **exact evidence:** The owner decision §7 requires exact FFmpeg/FFprobe 9.0.1, native arm64, exact executable digests, and one coherent native toolchain installation. Revision 13 §7.4 preserves that requirement. §12.2.1 strengthens the wording to “the same exact version-specific native FFmpeg toolchain installation subject/root,” but does not define how that subject/root is derived, what canonical path constitutes it, whether it must be a Homebrew keg, what provenance object identifies it, or how symlink/hardlink/copy cases establish common installation membership.
- **adversarial construction:** Copy the exact authorized FFmpeg and FFprobe executable bytes to an unrelated directory, or source the two exact binaries through different version-specific roots that happen to contain byte-identical executables. Each executable independently satisfies version, arm64 and digest. The specification does not define a canonical installation-root identity that decides whether the pair is coherent. Conversely, two locators may canonicalize through aliases into one underlying root, but no normative root-derivation algorithm says so.
- **consequence:** Individual tool binary authority is strong, but pair-coherence authority is not executable as a deterministic predicate. A future implementation must invent the meaning of “installation subject/root,” creating a hidden architecture choice and potentially different outcomes for copied exact bytes, aliases and multiple kegs.
- **repair-authority assessment:** **owner architecture decision required.** The owner approved “one coherent native toolchain installation” but did not freeze the identity mechanism or whether exact-byte copies outside the historical Homebrew installation count. Choosing a root/provenance model changes legal seed eligibility.

### RR13-3-F01

- **finding_id:** `RR13-3-F01`
- **class:** `MATERIAL_SPECIFICATION_CLOSURE`
- **challenged claim:** S3/S4 are fully closed echo/coherence surfaces such that producer omission of an A2R field fails independently of producer consistency.
- **exact evidence:** Revision 13 §7.4 says S3 path values are locators and S4 “may echo observed pre-build tool/source blob and version identity”; neither grants authority. P25/`DEPENDENCY_INVENTORY_DERIVATION_INVALID` explicitly fails an S3/S4 attempt to grant authority or a conflict with seed identity. The adversarial matrix covers self-consistent alternate toolchains and configured-locator disagreements. However, the specification does not declare a closed required S4 A2R field set, and P1’s exact echo tuple is the §7.2 repository/design authority tuple in S3, not the A2R seed-profile field set.
- **adversarial construction:** Use an otherwise eligible frozen subject, but have the producer emit S4 without one A2R-relevant echo such as Python formula lineage, dependency-lock identity, or one tool version/identity field. Because the verifier can independently authorize the actual subject, there need be no conflicting producer value. No named predicate explicitly says that this omission itself fails.
- **consequence:** Producer data still cannot grant seed eligibility, so the core non-selection property is preserved. But the stronger requested invariant — every required A2R echo is complete and omission fails — is not machine-closed. Therefore Target C is not fully closed as written.
- **repair-authority assessment:** **repairable within existing A2R authority.** A closed required echo schema/completeness rule can be specified while preserving verifier-derived eligibility and without granting any producer field authority. No new seed-profile choice is inherently required.

## 4. Target-by-target adversarial results

### Target A — Python profile authority

- alternate local Python 3.14.7: **fails by exact executable digest / profile requirement**;
- same version/formula but different executable bytes: **fails**;
- correct interpreter but wrong lock: **fails**;
- correct lock bytes but runtime packages mutated afterward: **not mechanically closed** — `RR13-3-AD-01`;
- copied executable with same bytes at unrelated path: **lineage/closure decision is not mechanically single-valued** — `RR13-3-AD-01`;
- historical personal venv path reused as authority: **explicitly rejected**;
- different run-scoped venv claiming same profile: path alone grants nothing, but exact closure-instantiation proof is **underspecified** — `RR13-3-AD-01`;
- verifier itself runs under a different Python: the verifier process interpreter is not automatically seed authority; no producer/caller grant path found;
- S3/S4 self-consistently describe an alternate Python: **fails P25**.

**Result:** interpreter binary identity and lock identity are frozen; installed runtime-closure identity is not.

### Target B — FFmpeg / FFprobe authority

- alternate same-version build with different bytes: **fails digest**;
- copied exact executable bytes outside Homebrew: individual digest/version/architecture can match, but pair installation membership is **undefined** — `RR13-3-AD-02`;
- FFmpeg/FFprobe from different roots: intended to fail, but root identity is **undefined** — `RR13-3-AD-02`;
- symlink/alias drift: explicit fail-closed language exists;
- one binary updated after the other: changed digest fails;
- self-consistent S3/S4 alternate toolchain: fails P25.

**Result:** individual binary profile authority is closed; coherent-pair installation identity is not.

### Target C — S3 / S4 echo-only status

- S3 points to alternate binary and S4 truthfully describes it: **cannot grant eligibility; fails frozen profile**;
- S4 claims frozen A2R digest while S3 points elsewhere: **cannot grant eligibility; conflict/locator mismatch fails**;
- producer omits an A2R field: **not independently guaranteed to fail** — `RR13-3-F01`;
- producer adds a new tool selector: V-18/P25 require zero producer/runtime security selectors; **fails**;
- producer changes lock path/digest: actual frozen-profile authorization remains verifier-derived; **fails**.

### Target D — future profile revision boundary

No automatic Homebrew upgrade acceptance, latest-formula selection, version range, equivalent-hash fallback, runtime-policy override, or controller-selected alternate seed was found. Current mismatch makes Generation B ineligible, and a profile change requires a narrow later owner-approved seed-profile revision.

### Target E — native architecture authority

Authority is exactly native `arm64`. Rosetta/x86_64 is ineligible. `arm64e`-only semantics without separate authority fail closed. A fat/universal object contributes only the unique applicable arm64 slice; missing/duplicate/ambiguous applicable arm64 metadata fails.

### Target F — Domain P

Canonicalization occurs before domain classification, so lexical symlink-prefix admission is not authorized. However Domain P is defined by membership in the “exact eligible run-scoped Python/runtime closure,” and that closure is not mechanically defined. Therefore arbitrary sibling directories are not authorized, but the exact membership test needed to reject post-install package injection or distinguish lawful closure members is not closed. External dylibs outside Domain P may only proceed if separately lawful under Domain H/system rules.

### Target G — Domain H

Closed. Admission requires both:

1. canonical event-time target under `/opt/homebrew/Cellar` on a path-component boundary; and
2. lawful closed dependency-graph reachability.

An arbitrary Cellar file, producer-supplied descendant, or Cellar enumeration does not grant authority. A symlink that appears inside Cellar but canonicalizes outside is outside Domain H. An outside locator that canonicalizes into Cellar is judged on the canonical target and still requires lawful graph reachability.

### Target H — evidence provenance

Closed. Historical Stage-A receipts are used to freeze A2R constants only. Revision 13 explicitly states Generation-B runtime evidence remains `NOT_OBSERVED`; later audits may not claim historical host-graph re-observation from current host state.

### Target I — owner decision fidelity

No regression to original auto-updating A2, permanent abstract A3, or A4 runtime/controller-selected seed authority was found. The selected A2R direction is preserved textually and producer selection is expressly forbidden. Full fidelity is nevertheless **not closed** because two owner terms that determine legal eligibility — Python runtime-closure attribution and FFmpeg/FFprobe coherent installation identity — remain non-mechanical and would require a new architecture choice to implement deterministically.

## 5. Closure matrix

| Check | Result | Basis |
|---|---|---|
| Python frozen constants | CLOSED | exact version/arm64/lineage label/executable digest/lock path+digest are fixed |
| Python executable-byte identity | CLOSED | exact SHA-256 + event-time same-byte rule |
| Python lock identity | CLOSED | exact path + SHA-256 constant |
| Python installed runtime closure | **OPEN** | `RR13-3-AD-01` |
| FFmpeg executable profile | CLOSED | exact version/arm64/digest |
| FFprobe executable profile | CLOSED | exact version/arm64/digest |
| FFmpeg/FFprobe pair coherence | **OPEN** | `RR13-3-AD-02` |
| S3/S4 cannot grant seed authority | CLOSED | verifier-side P25 + zero-selector rule |
| S3/S4 required A2R echo completeness | **OPEN** | `RR13-3-F01` |
| Profile drift | CLOSED | mismatch ineligible; later owner revision required |
| Native architecture authority | CLOSED | arm64 only; arm64e-only and Rosetta fail |
| Domain P | **OPEN** | inherits undefined runtime closure |
| Domain H | CLOSED | canonical Cellar path + lawful graph reachability |
| Historical/future evidence separation | CLOSED | Stage-A evidence not future Generation-B proof |
| Exact A2R operational fidelity | **OPEN** | AD-01 + AD-02 |

## 6. Terminal lane disposition

```text
LANE=RR13-3
ROLE=A2R_FROZEN_SEED_AUTHORITY
REVIEW_SUBJECT_SHA=7360cfb98c619eb21850405c3da613906a595c0a
REVIEW_SUBJECT_BLOB=5c9749a591640bdbb7fe5966b1724621a25f883c
BRANCH=review/gate0-rev13-r3-a2r-seed-authority-v1
BASE_VERIFIED=YES
LANE_VERDICT=NEEDS_ARCHITECTURE_DECISION
MATERIAL_FINDINGS=RR13-3-F01
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=RR13-3-AD-01,RR13-3-AD-02
PYTHON_PROFILE_AUTHORITY_CLOSED=NO
PYTHON_RUNTIME_CLOSURE_BINDING_CLOSED=NO
FFMPEG_PROFILE_AUTHORITY_CLOSED=YES
FFMPEG_PAIR_COHERENCE_CLOSED=NO
S3_S4_ECHO_ONLY_CLOSED=NO
PROFILE_DRIFT_FAIL_CLOSED=YES
NATIVE_ARCH_AUTHORITY_CLOSED=YES
DOMAIN_P_CLOSED=NO
DOMAIN_H_CLOSED=YES
HISTORICAL_FUTURE_EVIDENCE_CONFLATION=NO
OWNER_DECISION_FIDELITY=NO
MEMO_PATH=docs/agent-runs/run-20260922-gate0-rev13-independent-review-v1/lanes/RR13-3-a2r-seed-authority.md
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```

No remediation is proposed or performed in this lane.
