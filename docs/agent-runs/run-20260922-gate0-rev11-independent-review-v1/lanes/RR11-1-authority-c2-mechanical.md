# RR11-1 — Authority / Supersession / C² / Mechanical Review

**Lane:** `RR11-1`  
**Role:** `AUTHORITY_SUPERSESSION_C2_MECHANICAL`  
**Review subject:** `11f210a59175bc351aab766ba1a78a8035bdb72b`  
**Review-subject spec blob:** `5808c520de1dbdd7a8823381abe1ce98b1cb7752`  
**Branch:** `review/gate0-rev11-r1-authority-c2-v1`  
**Status:** `FINAL`  
**Lane verdict:** `PASS` with nonblocking findings `RR11-1-NB01`, `RR11-1-NB02`

## 1. Scope and review discipline

This is an independent review of Revision 11 only. The reviewer did not author Revision 11.

No implementation, remediation, specification edit, ruling edit, implementation-plan edit, build/sign,
Generation B, live Stage B, provider/model call, protected/archive-media action, runtime-policy approval or
Gate promotion was performed or authorized.

The branch was created from exactly
`11f210a59175bc351aab766ba1a78a8035bdb72b`. A pre-write comparison of the branch against that SHA was
`identical` with zero commits and zero changed paths.

Repository bootstrap was refreshed from canonical `main`, whose latest fetched head remained
`12e3b199591511f46c9e885008ad69237f462fb7`. That mutable project state was used only for orientation.
All substantive review conclusions below are against the frozen review subject and the separately pinned
authority objects named by the user.

Required frozen objects independently resolved as follows:

| Object | Required identity | Fresh result |
|---|---|---|
| Revision-11 spec | `5808c520de1dbdd7a8823381abe1ce98b1cb7752` | MATCH |
| Revision-11 successor ruling | `699fa924bdd9a5a229b44e96e7c9d56aa5728958` | MATCH |
| root ruling | `8259d48aac1bac40878a5288fc70e95f353431ac` | MATCH |
| B+D1 ruling | `82f035fbe45f4af99a72174b7af7bdb54609789e` | MATCH |
| Revision-8 convergence ruling | `9570052f5b3af5a180f13bbdcd1dc246566e2c1d` | MATCH |
| failed Revision-10 ruling | `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b` | MATCH |
| moderator convergence at `778079793affc04dfefd41f90b2da18fbd0ee41a` | `8003799e84682e11945b48dd6c2ad7d350c4d59c` | MATCH |
| Revision-11 moderator intake at `a831d13b87a59b518982e61058e3ca697f28e4f6` | `929e673b40e915eb9eb59997a5b5e52abe06319c` | MATCH |
| governing C² rev-6 | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | MATCH |
| frozen recovery implementation plan | `827ad4e19f56812562dc93376a36f33204800a8d` | MATCH |

The later freeze-record commit
`3425eba55d1fd45d5e3e948578fdce057ae2f362` was not treated as the review subject.

## 2. Target A — formal supersession

### 2.1 Root protocol

The root ruling's §6.1 requires a later durable record to:

1. declare its own `decision_record_id`;
2. name `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` in `supersedes`;
3. declare `authority` at least equal to the root record's;
4. be repository-resolvable at a tracked path.

The Revision-11 successor ruling satisfies those four root-defined conditions in its normative formal table:

- `decision_record_id =
  GATE0-REV10-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-22`;
- `record_class = DESIGN_AUTHORITY_RECORD`;
- `authority` explicitly records owner/user-delegated architecture/specification convergence, scoped to
  the same repository-local DESIGN authority class as the root;
- `authority_evidence_class =
  DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE`;
- `supersedes =
  GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`;
- the ruling exists at the declared tracked path at the review subject with blob
  `699fa924bdd9a5a229b44e96e7c9d56aa5728958`.

The authority field expressly excludes implementation, runtime-policy, execution, signing, provider/model,
protected-media and Gate-promotion authority. `implementation_authorized=false` and
`runtime_policy_decision=SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT` are explicit.

The recorded provenance is consistent with the pinned moderator convergence: RD11-01 explicitly directs the
Revision-11 writer to create a new successor record with those formal fields and to state the existing
owner/user delegation for architecture/specification convergence, at least equal in design class to the
root, while claiming no cryptographic owner attestation.

### 2.2 Scope and historical preservation

The normative successor-record table includes a separate `supersession_scope` field limiting supersession
to the explicitly named future-generation OD-1/B1 and directly dependent successor-design provisions.
§2 then states that unaffected root, B+D1 and Revision-8 decisions remain governing historical design
authority where they do not conflict with the selected successor rules.

The failed Revision-10 ruling remains byte-identical at its required blob and is explicitly described as
failed historical evidence, not retroactively validated. A comparison from failed Revision-10 subject
`47f4456ef813c081f26297237a0801358b5da7fe` to Revision 11 shows only the Revision-11 specification,
the new successor ruling, and Revision-11 author-run documentation changed; no predecessor ruling,
implementation code, C² contract or implementation plan was rewritten.

Accordingly, the root's four mandatory forward-supersession conditions are closed. One machine-readable
projection defect remains, recorded below as `RR11-1-NB01`; it does not invalidate the formal
root-protocol fields because the limiting scope exists in the normative record and P19(d) binds the exact
full authority-record bytes rather than a reduced JSON object.

`FORMAL_SUPERSESSION_CLOSED = YES`.

## 3. Target B — candidate/review time versus future controller

Revision 11 now separates the two authority phases.

**Candidate/review time:** §7.1/§7.3 permits static resolution of the candidate ruling, its formal fields and
the pinned predecessor/moderator objects. It explicitly says that the current pre-integration controller is
not claimed to contain the new ruling.

**Future execution/pre-entry:** only after independent review, later owner approval and integration may a
future evaluator freeze the then-governing controller commit as `base_controller_commit`. §7.2 fixes P19
arm (d) to a verifier-derived six-element tuple and requires:

- `commit_id = base_controller_commit`;
- exact `commit_id:repository_path` bytes;
- a derived blob id from those exact bytes;
- one deterministic ancestry resolution/equality rule;
- exact embedded successor `decision_record_id`.

Candidate, reviewer, sibling, mutable-worktree and later-ref substitution is explicitly prohibited.

P17 records the successor id and digest of the exact future arm-(d) authority bytes; it does not require the
current candidate SHA to become future runtime authority. A later lawfully integrated controller commit can
therefore become `base_controller_commit` without changing the review subject or bootstrapping authority
from itself. No authority cycle was found.

V-21 is now a `DOCUMENT_CHECK`, not a claim that the future controller condition is presently available.
It explicitly forbids deriving a future `base_controller_commit` or requiring the current pre-integration
controller to contain the ruling.

One static wording defect remains: V-21 says the moderator object is re-resolved “on candidate lineage,”
but the pinned moderator commit is not an ancestor of the review subject and its path is absent at the
candidate SHA. The object is nevertheless repository-resolvable at its separately pinned immutable commit.
That is `RR11-1-NB02`, not a future arm-(d) cycle or a current-controller PASS claim.

`AUTHORITY_LIFECYCLE_CLOSED = YES`.

## 4. Target C — governing C² rev-6

The governing C² object independently resolves to
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

C² §28 requires the bounded re-sign architecture to preserve, byte-identically where applicable:

- the signing-identity policy;
- the bundle-identifier policy;
- the designated-requirement form;
- the rendered entitlement policy from the unchanged renderer, which takes no mode input;
- no outgoing or incoming network-entitlement widening.

Fresh checks found:

1. Revision 11 does not modify the C² specification, entitlement renderer, signing/build implementation, or
   implementation plan.
2. `scripts/stage-b-render-entitlements.py` remains blob
   `77451d264f37d0290175bedacfe7c090371760a8`, has no execution-mode input and emits no network-entitlement
   key.
3. Revision 11 preserves `P14`: re-render from the same exact S1 must be byte-identical to S2.
4. Revision 11 preserves bundle/signing-policy checking through S4/P11 and the existing sign boundary.
5. Revision 11 keeps the designated-requirement expression out of tracked evidence for privacy, while the
   code-signing-layer Requirements binding remains governed through the CodeDirectory special-slot −2
   relation. This is a design constraint; this review makes no runtime claim that a future re-sign has
   occurred.
6. Revision 11's P7/P10 closure derives the exact expected entitlement policy from verifier-produced S1
   plus frozen renderer/schema semantics and independently prohibits network-entitlement widening.
7. The historical B1 digest literal does not occur in governing C² rev-6. Revision 11 retains B1 as
   historical evidence only; it does not reinterpret C² §28 as a requirement that every future generation
   equal one historical S8 byte literal.

A later generation may lawfully have different canonical S1 path values, but the C² preservation
requirement remains same-input/unchanged-policy reproducibility rather than a universal historical-B1
literal. No concrete C² contradiction introduced by verifier-derived dependency inventory or S1 ownership
was found.

`C2_AMENDMENT_REQUIRED = NO`.

## 5. Target D — fresh mechanical derivation

The following values were derived from the Revision-11 tables and rank statement, not copied from §3.3's
declared echoes.

| Quantity | Fresh derivation |
|---|---:|
| Nodes | **12** |
| Conditional nodes | **0** |
| Stages | **9** |
| Sub-stages | **5** |
| Rank groups | **10** |
| Dependency edges | **28** |
| Declared non-edges | **3** |
| Predicates | **29** |
| Failure codes | **29** |
| Verification checks | **21** |
| Tier-1 rows | **21** |
| Load-bearing table rows in §17 directory | **8** |
| P19 reference classes | **4** |
| P20 retention modes | **2** |
| Mode-B keys | **2** |

### 5.1 Graph closure

The rank groups are exactly ranks 0 through 9.

For all 28 dependency-edge rows:

- `consumer_rank > consumed_rank`;
- no self-edge exists;
- no future/same-rank dependency edge exists;
- no duplicate ordered pair exists.

The complete equal-rank unordered-pair set is exactly:

- `S1 — S3` at rank 1;
- `S1 — S4` at rank 1;
- `S3 — S4` at rank 1.

`TABLE-NONEDGES` contains exactly those three rows, with no missing or extra equal-rank pair.

### 5.2 Predicate / code closure

The 29 predicate identifiers are:

`P1, P2, P3a, P3b, P4, P5a, P5b, P6, P7, P8, P9, P10, P11, P12, P13, P14, P15, P16, P17,
P18a, P18b, P18c, P19, P20, P21, P22, P23, P24, P25`.

Every predicate maps to exactly one code row. Every code row is named by exactly one predicate. There are:

- zero duplicate predicate ids;
- zero duplicate code rows;
- zero missing predicate-to-code definitions;
- zero orphan codes;
- zero many-to-one failure-code mappings.

The historical codes `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` and
`BASELINE_ANCHOR_NOT_APPLIED` are absent from the live code table.

### 5.3 Tier-1 closure and non-recursion

Rows 1–18 cover all prerequisite predicates. Row 19 is the P22 aggregate; row 20 is the P23 coverage
closure; row 21 is the separately declared retained-evidence re-verification row and deliberately has no
predicate identity requirement.

Fresh enumeration found zero predicate omitted from the 21-row Tier-1 table.

P22 is not its own prerequisite: it aggregates rows 1–18. P23 excludes itself from its coverage domain and
is discharged by row 20. No predicate is its own gate.

### 5.4 Historical/live-branch scan

No live predicate/code/Tier-1 table row reinstates historical B1 as a pass condition.

No live `OD-1(a)` branch exists. Its occurrences are historical, negative or prohibited-selector text.

No S5 or S6 node exists. Occurrences of `S5`/`S6` are removal/history explanations only.

### 5.5 Internal references / V-20 / plan preservation

A section-reference scan found no stale internal reference. The apparent unmatched numeric references
`§11.5`, `§15.3` and `§28` are explicitly references into governing C², not missing sections of
Revision 11.

V-20's marker set has zero occurrences of `TODO`, `TBD`, `FIXME` or `XXX` outside V-20's own
self-declaring row. No heading is devoid of substantive body content before the next same-or-shallower
heading.

The frozen recovery implementation plan still resolves byte-exactly to
`827ad4e19f56812562dc93376a36f33204800a8d`; the Revision-11 candidate did not mutate it. The plan remains
stale lower-authority material and is not execution authorization.

## 6. Target E — P19/P20

P19 has exactly four reference classes:

1. `PATH_REFERENCE`;
2. `FILE_BLOB_REFERENCE`;
3. `COMMIT_OBJECT_REFERENCE`;
4. `AUTHORITY_DESIGN_RECORD_REFERENCE`.

P20 has exactly two modes:

1. Mode A — `RETAINED_OBJECT`;
2. Mode B — `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`.

The authority design record remains ordinary Mode A. P17's authority-record digest is not exempt from
pre-image resolution; arm (d) resolves the exact authority-record bytes and their blob/digest relation.

No producer field, artifact field, label, runtime-policy field or narrative selects a retention mode.

Mode B's closed membership has exactly two keys:

1. `requirements_blob_sha256`;
2. `cms_signature_blob_sha256`.

The all-zero unbound −4/−6 slot state is outside the recorded-evidence-value domain and does not create a
third mode.

Candidate-time authority verification is a static review function and is not P19(d). P19(d) is reserved for
the future integrated-controller evaluation described in §7.2.

## 7. Findings

### RR11-1-NB01 — canonical machine-readable projection omits the bounded supersession scope

- **finding_id:** `RR11-1-NB01`
- **class:** `NONBLOCKING`
- **challenged claim:** the successor record's canonical machine-readable projection fully represents the
  bounded supersession declared by the normative record.
- **exact evidence:** the successor ruling's formal field table contains
  `supersession_scope = only the explicitly named future-generation OD-1/B1 and directly dependent
  successor-design provisions...`. Its immediately following block is labelled **Canonical
  machine-readable projection**, but that JSON includes `supersedes` and omits `supersession_scope`.
  The same ruling's §2 states that supersession is limited and unaffected predecessor decisions remain
  governing where non-conflicting.
- **deterministic reasoning:** a consumer of the full normative Markdown record can recover both the
  superseded record id and the limiting scope. A consumer restricted to the labelled canonical JSON can
  recover only the root record id and cannot distinguish bounded supersession from whole-record
  supersession. The projection is therefore lossy with respect to a formally declared field.
- **consequence:** this is a representation asymmetry and could cause a machine-only consumer to over-read
  the supersession scope. It does **not** defeat the root §6 formal trigger in this frozen candidate:
  `decision_record_id`, `supersedes`, equal-class `authority`, and repository resolvability are all
  present in the normative record, and future P19(d) binds the exact full authority-record bytes rather
  than the reduced JSON projection.
- **repair-authority assessment:** correction fits existing owner-delegated design/specification authority;
  no new architecture decision, implementation authority or runtime-policy decision is required. This lane
  performs no repair.

### RR11-1-NB02 — V-21 overstates “candidate-lineage” locality for the pinned moderator object

- **finding_id:** `RR11-1-NB02`
- **class:** `NONBLOCKING`
- **challenged claim:** V-21 can literally re-resolve the moderator object “on candidate lineage.”
- **exact evidence:** V-21 says to re-resolve the moderator plus the new ruling “on candidate lineage.”
  Fetching
  `docs/agent-runs/run-20260922-gate0-rev10-independent-review-v1/moderator-convergence-and-rev11-direction.md`
  at the candidate SHA returns NOT_FOUND. Comparing moderator commit
  `778079793affc04dfefd41f90b2da18fbd0ee41a` with review subject
  `11f210a59175bc351aab766ba1a78a8035bdb72b` reports `diverged` with merge base
  `e70b46aa3607d8719f06eecb0828f53b066ace0d`. The same moderator path resolves at its pinned commit to
  required blob `8003799e84682e11945b48dd6c2ad7d350c4d59c`.
- **deterministic reasoning:** the moderator authority object is immutable and repository-resolvable, but it
  is not in the candidate commit's ancestry/tree. Therefore “on candidate lineage” cannot literally apply
  to that moderator path. §7.3's broader candidate-time rule remains satisfiable by resolving the separately
  pinned moderator commit; the future P19(d) controller lifecycle is unaffected.
- **consequence:** V-21's static resolution wording is narrower than the actual repository topology. This
  does not create a current-controller PASS, does not require a candidate SHA to become runtime authority,
  and does not create an authority bootstrap cycle.
- **repair-authority assessment:** wording/check-domain correction fits existing design/specification
  authority; no new architecture choice is required. This lane performs no repair.

No `MATERIAL_BLOCKER` finding was identified.

No `NEEDS_ARCHITECTURE_DECISION` finding was identified.

## 8. Terminal lane disposition

```
LANE=RR11-1
ROLE=AUTHORITY_SUPERSESSION_C2_MECHANICAL
REVIEW_SUBJECT_SHA=11f210a59175bc351aab766ba1a78a8035bdb72b
REVIEW_SUBJECT_BLOB=5808c520de1dbdd7a8823381abe1ce98b1cb7752
BRANCH=review/gate0-rev11-r1-authority-c2-v1
BASE_VERIFIED=YES
LANE_VERDICT=PASS
MATERIAL_FINDINGS=NONE
NONBLOCKING_FINDINGS=RR11-1-NB01,RR11-1-NB02
ARCHITECTURE_DECISION_FINDINGS=NONE
FORMAL_SUPERSESSION_CLOSED=YES
AUTHORITY_LIFECYCLE_CLOSED=YES
C2_AMENDMENT_REQUIRED=NO
DERIVED_NODE_COUNT=12
DERIVED_EDGE_COUNT=28
DERIVED_PREDICATE_COUNT=29
DERIVED_FAILURE_CODE_COUNT=29
DERIVED_VERIFICATION_CHECK_COUNT=21
DERIVED_TIER1_ROW_COUNT=21
P19_CLASS_COUNT=4
P20_MODE_COUNT=2
SPEC_MUTATED=NO
RULING_MUTATED=NO
PLAN_MUTATED=NO
IMPLEMENTATION_AUTHORIZED=NO
LIVE_STAGE_B_AUTHORIZED=NO
```

No remediation was performed.
