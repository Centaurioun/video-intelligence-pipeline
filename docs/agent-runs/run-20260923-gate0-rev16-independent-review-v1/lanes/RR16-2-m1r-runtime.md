# RR16-2 — Independent Adversarial Review: M1R Traversal, Symlink Scope, S4, Domain P/H

**Lane:** `RR16-2`  
**Role:** `M1R_TRAVERSAL_SYMLINK_S4_DOMAIN`  
**Review subject:** `948f726f144dc591eb7629ff417a199870b3bcbf`  
**Spec blob:** `3f5afcee6fd001d692367cf75c4949efabf6af3a`  
**Ruling blob:** `b0a749b03cda474783d820fcfa26261378728fbd`  
**Branch:** `review/gate0-rev16-r2-m1r-runtime-v1`  
**Review class:** independent, adversarial, review-only  
**Execution boundary:** no implementation, remediation, profile-freeze measurement, host runtime scan, `otool`, `file`, Homebrew, pip, venv provisioning, build/sign, Generation B, live Stage B, provider/model activity, dependency download, or protected media.

## 1. Base and authority verification

The review branch was created from exactly
`948f726f144dc591eb7629ff417a199870b3bcbf`. Before this memo write, GitHub comparison reported the
branch and frozen subject as identical: zero commits ahead, zero behind, zero changed paths, merge base
exactly the frozen subject.

At that exact frozen subject:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  resolves to blob `3f5afcee6fd001d692367cf75c4949efabf6af3a`;
- `docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md`
  resolves to blob `b0a749b03cda474783d820fcfa26261378728fbd`;
- the frozen recovery implementation plan remains blob
  `827ad4e19f56812562dc93376a36f33204800a8d`.

The separately pinned M1R owner decision was independently read at:

- commit `e7c3bb00fe6133d709506ab441ea1489bc20eaa8`;
- blob `ccd39d7f31241514e50156a8a68a4d7765d079d2`;
- token `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`.

The binding RR14 moderator convergence was independently read at:

- commit `0e44fa59022fd22c833539211f9dbaf63af8510d`;
- blob `3aa01a6aa09230962180770b58792feb9028530f`.

The Revision-16 ruling's normative field table and canonical JSON projection were independently reparsed:
both contain 76 unique fields, have identical field-name sets, and have exact typed-value equality. Every
authorization/attestation boolean required to remain negative is `false`.

No author-side success statement was treated as independent proof.

## 2. Executive disposition

`LANE_VERDICT = BLOCKED`.

Revision 16 closes the original RR14-2 generation-binding defect and the exact S4-key-set defect, and it
substantially closes the ordinary static-tree traversal, cross-root scope, path-identity, hardlink, Domain-P,
Domain-H and producer-echo cases.

Two material specification-closure defects remain in the exact traversal/canonicalization boundary:

1. symlink canonical-target resolution is not total for a symlink cycle or other non-dangling
   canonicalization failure; such an entry is not normatively assigned a terminating fail-closed outcome,
   despite this lane's explicit cycle falsifier;
2. exhaustive enumeration has no mechanical population-stability/snapshot or equivalent detection law,
   so a directory population can change during traversal without the immutable-per-file byte rule detecting
   the insertion/removal/rename. This contradicts the stronger claims that enumeration is complete, that
   native insertion/removal necessarily changes the profile, and that a producer population change fails
   P25.

These are specification-closure defects inside the already owner-approved M1R architecture. No new owner
architecture selection is required.

## 3. Findings

### RR16-2-F01 — symlink canonicalization is not total for cycles

- **finding_id:** `RR16-2-F01`
- **class:** `MATERIAL_SPECIFICATION_CLOSURE`
- **challenged claim:** directory/file symlink handling is completely fail-closed, cannot enlarge a scan
  root, and terminates deterministically for every symlink entry.
- **exact evidence:** §12.2.1's enumeration law classifies (a) “a symlink whose canonical target is a
  directory”, (b) “a symlink whose canonical target is a regular file”, and separately says a dangling
  symlink fails. The file-symlink law then enumerates dangling, outside-both-roots, inside-exactly-one-root,
  and both-roots states. It does not define the outcome when canonical target resolution itself cannot
  produce a target because the symlink graph is cyclic. The specification contains no `symlink cycle`,
  `ELOOP`, or equivalent canonicalization-failure rule, and the Tier-1 matrix has dangling/outside/alias
  cases but no cycle case.
- **adversarial construction:** create a symlink chain beneath either authorized scan root whose resolution
  returns to a previously visited symlink. `lstat` correctly classifies the encountered entry as a symlink,
  but canonical-target resolution yields neither a canonical directory, canonical regular file, nor a
  dangling target. The written state partition therefore does not assign the required terminating result.
  The same construction can be reached from what would otherwise be treated as a directory-symlink path or
  a file-symlink alias chain.
- **consequence:** one implementation can explicitly reject the canonicalization error, another can map it
  to an implementation-specific error class, and an incautious resolver can loop/retry without a
  specification-defined terminal state. The requirement “fail eligibility and do not traverse” is therefore
  not mechanically closed for the cycle falsifier. This prevents full closure of exhaustive-enumeration
  termination and both directory/file-symlink handling, and Domain-P profile derivation inherits the gap.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. M1R and the RR14 moderator
  already selected bounded lstat-first traversal with symlink failure semantics; totalizing the unresolved
  canonicalization state does not require a new architecture choice.

### RR16-2-F02 — directory-population race defeats complete event-time enumeration

- **finding_id:** `RR16-2-F02`
- **class:** `MATERIAL_SPECIFICATION_CLOSURE_AND_OWNER_FIDELITY`
- **challenged claim:** `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` is an exhaustive deterministic event-time
  profile in which insertion/removal/relocation/replacement of a native member necessarily changes the
  profile and producer population change fails closed.
- **exact evidence:** the RR14 moderator binding direction requires enumeration order to be irrelevant but
  traversal to be “finite and complete”. Revision 16 §12.2.1 says to recursively enumerate every directory
  entry beneath every real directory and defines immutable bytes for each regular file, but gives no
  population snapshot, directory-generation token, before/after population equality check, re-enumeration
  closure, or other mechanical rule that proves the set of directory entries stayed stable while the walk
  ran. §5.2 P25 nevertheless states that “producer population change” fails closed; §13.1's failure-code
  description includes a “source-race” attack; and §12.2.1 later claims addition/removal/relocation of a
  native member changes the profile. The Tier-1 TOCTOU rows protect a file's bytes after its first verifier
  read, but do not exercise directory-population insertion/removal/rename during traversal.
- **adversarial construction:** after the verifier has enumerated directory `D` but before the full
  two-root walk is complete, add a supported native Mach-O pathname under `D` (or move a native pathname
  from an unvisited subtree into an already-enumerated subtree). Every file that the verifier did read still
  satisfies the one-immutable-byte-image rule. The new pathname can nevertheless be absent from the
  completed row set. The inverse construction removes or relocates an entry after it has been enumerated.
- **consequence:** the same logical event-time runtime population can yield different manifests depending
  on traversal timing, and an injected native pathname can exist at eligibility completion without being in
  the recomputed profile. Thus “every real directory entry”, insertion/removal sensitivity, deterministic
  termination/completeness, exact Domain-P membership, and the claimed fail-closed producer-population rule
  are not all mechanically guaranteed by the current text. This does not create current Generation-B
  authority because the real baseline remains absent; it is a future-eligibility specification defect.
- **repair-authority assessment:** `REPAIRABLE_WITHIN_EXISTING_M1R_AUTHORITY`. The owner decision already
  requires a deterministic bounded scan and exact insertion/removal sensitivity, and the RR14 moderator
  already required finite complete enumeration. No new M1R architecture selection is needed.

## 4. Target-by-target adversarial result

### Target A — `GENERATION_NAMESPACE_V1`

**CLOSED.** P2 remains the sole verifier-derived, producer-nonselectable generation identity. The exact
namespace and venv formulas are fixed. The namespace requires verifier-exclusive atomic
create/acquire-if-absent semantics with a non-existence precondition; pre-existing namespace, collision,
prior-generation reuse, same-generation reuse, alias/symlink substitution, canonical-root mismatch,
different-generation ownership, or inability to establish exclusive ownership fails P25.

Crucially, the specification explicitly says this is a future eligibility invariant and authorizes no
`mkdir`, directory creation, venv creation, provisioning, package installation or profile-freeze
measurement. The design therefore defines the future reservation invariant without itself granting the
operation.

### Target B — venv authority

**CLOSED as a binding/authority rule.** The exact generation path is locator/binding only. Eligibility still
requires the exact frozen base interpreter subject, exact frozen lock path and digest, and—once one exists—
the exact later owner-pinned M1R native profile. A historical Stage-A path, wrong interpreter, wrong lock,
missing baseline, copied otherwise self-consistent alternate root, or S3/S4/runtime-policy alternate locator
does not gain authority.

Current Generation B remains blocked because the authoritative M1R baseline does not exist.

### Target C — exhaustive enumeration

**NOT CLOSED.** Static-tree coverage is materially improved: every real directory recurses, including
hidden/dot and arbitrarily deep package trees; suffix/package/site-packages/known-directory/host-discovery
shortcuts are forbidden; regular files are byte-classified rather than suffix-classified; unsupported
filesystem object types fail. `RR16-2-F01` leaves a non-total cycle state, and `RR16-2-F02` leaves
population completeness/timing non-single-valued.

### Target D — directory symlinks

**NOT FULLY CLOSED.** A resolvable symlink whose canonical target is a directory is unequivocally
non-traversable and fails the entire closure. Inside→inside, base→venv, venv→base and inside→outside
directory-target cases cannot silently widen traversal. `RR16-2-F01` remains for a symlink cycle where no
canonical directory/file target can be produced.

### Target E — file symlinks / cross-root scope

**NOT FULLY CLOSED.** For resolvable chains, the alias itself creates no row; outside target fails; an
inside-exactly-one-root target receives the target-owning scope and canonical root-relative path; venv→base
is explicitly BASE_RUNTIME; the symmetric base→venv result follows the same generic rule; repeated aliases
collapse to the one canonical target; disjointness makes dual ownership invalid. `RR16-2-F01` remains for
canonicalization cycles.

### Target F — root disjointness

**CLOSED.** After canonicalization, equality, either ancestor/descendant relationship, or any canonical
overlap producing ambiguous ownership fails P25. Lexically different but canonically equal roots therefore
do not create two scopes.

### Target G — path/string identity

**CLOSED for successfully canonicalized pathnames.** Manifest identity is the non-empty canonical
root-relative path's exact lossless UTF-8 bytes. Leading slash and `.`/`..` components after
canonicalization are forbidden; Unicode normalization and case folding are explicitly forbidden;
normalization-lookalike and filesystem-permitted case-variant canonical pathnames remain distinct;
non-lossless UTF-8 fails. Root escape is rejected by the root/symlink domain law.

The unresolved canonicalization-cycle problem is recorded separately as `RR16-2-F01`; it is not an
ambiguity in the byte identity of a successfully canonicalized pathname.

### Target H — hardlink semantics

**CLOSED.** Distinct canonical pathnames to the same inode remain distinct pathname subjects. No inode
identity is introduced. Because each row carries scope + canonical relative pathname + digest and the
member count precedes all serialized rows, two hardlink pathnames contribute two rows and two members when
both canonical pathnames are enumerated, even though their byte digests are equal.

### Target I — S4 exact key set

**CLOSED.** There are exactly two active-state key sets. Duplicate object members fail before schema
validation; literal spelling is required; undeclared keys, aliases/synonyms, missing keys, wrong types,
forbidden conditional keys and verifier conflicts fail P25. In `NOT_OBSERVED`, digest/count are absent
and even null/empty/zero placeholders fail. In `MEASURED_AND_OWNER_PINNED`, both are required together.
No third key-set state is valid. S4 remains non-authoritative.

This closes the substance of `RR14-2-F04`.

### Target J — Domain P

**NOT FULLY CLOSED.** The semantic rule is correct: the two roots are bounded scan containers, not lexical
grants; Domain-P native seed membership requires exact recomputed owner-pinned M1R-profile membership;
pure-Python/data files are not native seeds; a native dependency outside the roots must qualify separately
under Domain H/system. But Domain P's exact event-time membership inherits the traversal-totality and
population-completeness defects in `RR16-2-F01` and `RR16-2-F02`.

### Target K — Domain H / FFmpeg

**CLOSED.** The frozen FFmpeg and FFprobe binaries must realpath into one shared canonical
`/opt/homebrew/Cellar/ffmpeg/<keg-id>` and separately satisfy exact A2R version/architecture/digest
identity. Different kegs, copied binaries elsewhere and mutable `/opt/homebrew/opt/ffmpeg` aliases do not
grant authority. A Cellar target is Domain H only when canonically beneath Cellar **and** deterministically
graph-reachable from a lawful seed/already-admitted dependency. Arbitrary or graph-unreachable Cellar files
are not admitted.

### Target L — producer non-selection

**NOT FULLY CLOSED mechanically.** All declared selector/echo surfaces are correctly non-authoritative:
producer/config/runtime policy cannot choose the Python base root, venv root, generation namespace, M1R
baseline digest/count, FFmpeg keg, optional seed or dependency-list membership/cardinality/family/order by
self-consistent alternate echoes. The remaining defect is `RR16-2-F02`: P25 explicitly promises producer
population change fails closed, but the traversal law does not mechanically detect a population mutation
that occurs across directory-enumeration timing.

### Target M — baseline state

**CLOSED / honest.** `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`. No authoritative digest/count is
present or inferable. Synthetic profile fixtures are test-only. Future local profile-freeze measurement
requires separate owner authorization and yields measured evidence only; a later narrow owner-approved
seed-profile record must pin it before it becomes Generation-B authority.
`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

## 5. Original RR14-2 finding closure

| Original finding | Revision-16 result |
|---|---|
| `RR14-2-F01` | **CLOSED** — exact P2-derived namespace/venv locator plus exclusive verifier reservation and explicit no-current-operation authority close the generation-binding defect. |
| `RR14-2-F02` | **NOT FULLY CLOSED** — recursive static-tree coverage is present, but `RR16-2-F01` and `RR16-2-F02` leave deterministic termination/population completeness non-total. |
| `RR14-2-F03` | **NOT FULLY CLOSED** — resolvable cross-root file-symlink scope and path identity are single-valued; `RR16-2-F01` leaves cyclic canonicalization without a normative terminal state. |
| `RR14-2-F04` | **CLOSED** — exact two-state key sets, all undeclared-key rejection, duplicate-key rejection, alias/type/conflict rules and conditional digest/count presence are explicit. |

No finding in this lane requires reopening the M1R owner selection.

## 6. Owner-decision fidelity and authorization

The substantive M1R choices remain preserved: permission-shaping native closure rather than full Python
supply-chain attestation; exact frozen interpreter/lock; exact owner-pinned native profile before
Generation B; coherent FFmpeg keg identity; Domain P profile membership rather than lexical containment;
Domain H graph reachability; empty optional registry; current baseline `NOT_OBSERVED`; later profile-freeze
measurement separately authorized; later owner pinning required.

However `OWNER_DECISION_FIDELITY = NO` for closure certification because `RR16-2-F02` means the
owner-required deterministic bounded profile and insertion/removal sensitivity are not yet mechanically
single-valued for a changing directory population. This is a specification-fidelity gap, not a different
owner decision.

No implementation, implementation-plan modification/execution, profile-freeze measurement, venv
provisioning, dependency installation/download, host/runtime scan, `otool`, `file`, Homebrew query, pip
operation, build/sign, Generation B, live Stage B, provider/model activity, protected media, runtime-policy
approval or Gate promotion was performed or authorized by this lane.

## 7. Lane disposition

```
LANE=RR16-2
ROLE=M1R_TRAVERSAL_SYMLINK_S4_DOMAIN
REVIEW_SUBJECT_SHA=948f726f144dc591eb7629ff417a199870b3bcbf
REVIEW_SUBJECT_BLOB=3f5afcee6fd001d692367cf75c4949efabf6af3a
BRANCH=review/gate0-rev16-r2-m1r-runtime-v1
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=RR16-2-F01,RR16-2-F02
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
GENERATION_NAMESPACE_CLOSED=YES
RUN_SCOPED_VENV_BINDING_CLOSED=YES
EXHAUSTIVE_ENUMERATION_CLOSED=NO
DIRECTORY_SYMLINK_CLOSED=NO
FILE_SYMLINK_SCOPE_CLOSED=NO
ROOT_DISJOINTNESS_CLOSED=YES
PATH_STRING_IDENTITY_CLOSED=YES
HARDLINK_SEMANTICS_CLOSED=YES
S4_EXACT_KEYSET_CLOSED=YES
DOMAIN_P_CLOSED=NO
DOMAIN_H_CLOSED=YES
PRODUCER_NONSELECTION_CLOSED=NO
BASELINE_NOT_OBSERVED_HONEST=YES
OWNER_DECISION_FIDELITY=NO
MEMO_PATH=docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-2-m1r-runtime.md
MEMO_COMMIT=<filled-by-commit-handoff>
MEMO_BLOB=<filled-by-commit-handoff>
CHANGED_PATHS=docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-2-m1r-runtime.md
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
IMPLEMENTATION_AUTHORIZED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
```
