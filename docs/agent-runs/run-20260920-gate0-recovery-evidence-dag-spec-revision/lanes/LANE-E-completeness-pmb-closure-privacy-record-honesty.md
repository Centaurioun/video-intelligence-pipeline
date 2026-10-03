# LANE-E — Completeness / `P-MB` Closure / Privacy / Record Honesty

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Lane:** `LANE-E-completeness-pmb-closure-privacy-record-honesty`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec/audit/contract/plan/code/test/
schema/script/`COORDINATOR_STATE.md`/`main` edit; no `git add`/`commit`/`push`/`reset`/`clean`/`checkout`;
no build/sign/`codesign` mutation/`swift build`/live probe/network/provider call/model download/dependency
install; no nested delegation.
**Verdict:** `LANE_E_COMPLETE` (§8).

---

## 0. Preflight — identity of the subject (first action)

| Item | Expected | Observed | Result |
|---|---|---|---|
| `git rev-parse HEAD` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | **MATCH** |
| branch | `controller/gate0/portfolio-v1` | `controller/gate0/portfolio-v1` | **MATCH** |
| canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | local == `origin/main` == same | **UNCHANGED** |
| spec at `HEAD` — blob | `33278b3b60f2a918cf8143a41503a16d08d0e675` | identical (`git rev-parse HEAD:<spec>`) | **MATCH** |
| spec at `HEAD` — sha256 | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | identical | **MATCH** |
| spec at `HEAD` — lines | 774 | 774 | **MATCH** |
| **spec WORKTREE state** | (frozen subject expected) | **`M` — mutated mid-session by a concurrent writer** (blob `08fdcf80899af88e05ca1245a09551a06c6169f8`, 1159 lines) | **§7 E-1** |

All analysis below is anchored to the **frozen `HEAD` blob `33278b3b…` (774 lines)**; I never modified the
worktree spec. Line numbers without a `v2` prefix are frozen-blob line numbers. Observations about the
in-progress worktree revision are labelled `v2` and are **not** a review of it (it is unstaged and was
still changing during this session).

## 1. Model / reasoning attestation

**Intended and required:** provider `deepseek-official`, model `deepseek-flash`, reasoning `high`.
**Effective — VERIFIED** from two supported surfaces, agreeing:

1. `~/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash,
   reasoningEffort: high}` (`MEASURED`).
2. This session's own DSH descriptor, decompressed and filtered for the three keys → exactly one
   occurrence each of `"agentModel":"deepseek-flash"`, `"agentProvider":"deepseek-official"`,
   `"agentReasoningEffort":"high"` (`MEASURED`).

No `MODEL_VERIFICATION_BLOCKED`; no `ESCALATION_REQUIRED` (the work is `high`-scope evidence
reconciliation and privacy/record-honesty synthesis, and was executed at that level).

---

## 2. Normative fragment A — privacy rule set (ready to merge)

These paragraphs replace frozen §10.1–§10.4 and the `V-12`/`V-13` expectations. `PR-n` is the anchor for
the per-field table (§3) and for the closure rows `P-MB-15`/`P-MB-16` (§4).

**PR-1 — Evidence-minimization admission rule (`I-9`).** A field may enter tracked evidence **only if** it
is (1) consumed by a named governing predicate, (2) consumed by the renderer, build, or sign boundary,
(3) required to reproduce a governed output, **or** (4) required for provenance under frozen authority —
**and** it is the family of least-exposing values that satisfies that ground. Where a predicate needs only
a cryptographically derived value, the human-readable form is **inadmissible** even when the derived form
was computed from it. Anything else is excluded, whatever a capture tool emitted.

**PR-2 — Closed render-input field set (`S1`).** `S1` contains exactly three groups and nothing else: the
eight read roots `roots.worktree`, `roots.worktree_src`, `roots.python`, `roots.python_runtime`,
`roots.model`, `roots.synthetic`, `roots.ffmpeg`, `roots.ffprobe`; `tool_dependency_roots` and
`python_dependency_roots`; and the effective write root under the renderer's own fallback
(`roots.output`). `S1` carries **no** digest, copy, fingerprint, or personal field of raw discovery, and
no key of the discovery `signing` object. The set is closed by construction: the instrument is a static
extraction of the renderer's key literals plus a set difference against the declared union; any extra key
or any omission fails. `MEASURED` (this session): `scripts/stage-b-render-entitlements.py` reads exactly
those 8 `roots.*` keys (`:15`), extends with `tool_dependency_roots` and `python_dependency_roots`
(`:16`–`:17`), resolves the write root as `--output-root or roots.output` (`:24`), and reads no
`signing.*` key. **Normative text must enumerate the eight key names**; a self-referential phrase
("the eight keys the renderer reads") is not a closed set (v2 §11.2 currently uses the self-referential
form — finding N-7).

**PR-3 — Raw-discovery prohibition, including the tracked ledger.** Raw discovery bytes, and any digest,
fingerprint, or personal field derived from them, **MUST NOT** appear in **any tracked artifact**,
**including the tracked run ledger** `docs/agent-runs/<run_id>/ledger.md`. A diagnostic raw-discovery hash,
if computed, remains **local and untracked** and **MUST NOT** be copied into the ledger or into any tracked
file. The discovered `signing` object (its `common_name`, its identity hash, and the object as a whole) is
inadmissible in every tracked artifact.

**PR-4 — Ledger value-home partition (consistency with every place the old text names the ledger).**
Where the frozen text names the run ledger as a lawful value home (`§4.4` L222; `§7.1` L317; `§16`
L767–768), that home is preserved for **governed artifact identities only** — `S7`'s and `S9`'s commit
SHAs and the disposition records — and is **expressly not available** for raw-discovery-derived values or
for any personal-data class. The two ledger roles are disjoint: forward identity recording is permitted;
raw-discovery and personal propagation is forbidden.

**PR-5 — Signing-identity derived-value rule.** The only signing-identity values admissible in tracked
evidence are cryptographically derived values, each consumed by a **named** predicate:

| # | Retained derived value | Consumption |
|---|---|---|
| a | bundle identifier (non-personal artifact identity) | `P18` (frozen) / `P15` (v2) |
| b | designated-requirement digest = `CodeDirectory` special slot −2 = `sha256(Requirements blob)` | the signing-identity-drift predicate |
| c | `sha256(CMS-Signature blob)`, recorded under **its own name** | the signing-identity-drift predicate |

**NOT admissible:** a human-readable certificate common name; an email address; a personal name; the
designated-requirement **expression** (even though it is a requirement form, not a value); or a team
identifier. Re-reading the team identifier at seal time is permitted **only** as a transient comparison
input; it is not retained. The bundle identifier + the slot −2 digest transitively bind any team-identifier
drift, so no predicate loses reachability by dropping the team-identifier string. *Sharpening over the
architecture authority:* architecture review §4.1 `N4b` step 1 lists "the team identifier" as a re-read
governed field; this rule permits the transient re-read but refuses retention, and `P18`'s team-identifier
arm is deleted.

**PR-6 — The two elided blobs and their digests.** The `Requirements` blob and the `CMS-Signature` blob are
**elided** from the retained projection. (a) The `Requirements` digest **is** `CodeDirectory` special slot
−2, so the elision is provably of the *sealed* blob and the recorded digest is re-checkable against the
retained `CodeDirectory`. (b) The `CMS-Signature` digest is recorded in the seal manifest; the CMS signs
the `CodeDirectory`, not vice versa, so that digest is **not self-anchorable** and is bound only by the
measurement-time derived-value comparison. The CMS digest **MUST NOT** be described as a
"certificate-subject digest"; it is the digest of the whole CMS blob, and naming it a subject digest would
assert a semantic targeting the retained bytes do not support.

**PR-7 — Exact statement of what later semantic inspection is unavailable.** Because the `Requirements`
and `CMS-Signature` blobs are elided, **later semantic inspection is unavailable by design**: a later
auditor can verify the *recorded* elision digests against the retained `CodeDirectory`/manifest, but cannot
read the designated-requirement expression, cannot resolve the certificate chain, cannot read the leaf
common name or any embedded email address, cannot recover the CMS `signingTime` authenticated attribute,
and cannot re-run `codesign` semantics over the elided bytes. No predicate may claim a post-seal CMS- or
Requirements-semantic check. Re-verifiable identity is partitioned into exactly two closed classes:
`INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` and `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`.

**PR-8 — The retained projection is not the bundle, and residual honesty.** The retained object is the
minimum byte set that keeps every governed measurement independently re-derivable; it is **not** the signed
bundle, and it must never be described as retaining the bundle. Residual: the retained executable code
region contains the absolute build-path substring (a local user-path value). This is a **pre-existing**
exposure, not net-new; it must be recorded as a named residual with the count measured **at the revision's
own base**, and it must not be reported as "zero personal data". (v2 §7.9 already does this, measuring 206
tracked files; the architecture authority measured 198 at its own base — the figure must ride the base.)

**PR-9 — C² rev-6 §28 designated-requirement tension, resolved explicitly.** C² rev-6 §28 (`:1152`) requires
"the same **designated-requirement form**" to be preserved across a bounded re-sign. This revision honours
that requirement **at the code-signing layer** (the `CodeDirectory` special slot −2 binds the same
`Requirements` blob byte-for-byte) while retaining only the **digest**, never the human-readable
expression, in tracked evidence. Because §28 names the *form*, this revision **supersedes** §28's wording
for tracked evidence and records that supersession explicitly (scope, reason, and that no C² edit is made
by this revision). The tension must be stated, not silently resolved; a reader of §28 alone must be able to
find the disposition here.

---

## 3. Normative fragment B — per-field privacy disposition

`OLD RETENTION` = frozen 774-line text. `NEW RETENTION` = A′ projection + PR-1…PR-9.
`CONSUMING PREDICATE` = the named consumer after the revision.

| FIELD | OLD RETENTION | NEW RETENTION | PERSONAL-DATA RISK | CONSUMING PREDICATE |
|---|---|---|---|---|
| 8 `roots.*` read roots + `roots.worktree_src` | in `S1` (tracked) | in `S1` (tracked, canonical) | low: absolute local user path | renderer; anchor check; `P19`/`P23` |
| `tool_dependency_roots`, `python_dependency_roots` | in `S1` | in `S1` | low: paths | renderer; `P19`/`P23` |
| effective write root (`roots.output`) | in `S1`; echoed in `S3` | in `S1`; provenance token in `S3` | low: path | renderer; `OUTPUT_ROOT_AMBIGUOUS` |
| raw `host-discovery.json` (whole object) | untracked; **its digest permitted in the tracked ledger** (frozen L553–554) | **excluded**; no bytes/digest/fingerprint in any tracked artifact, ledger included | **high**: carries the `signing.common_name` personal value | none (forbidden, PR-3/PR-4) |
| `signing.common_name` (human-readable leaf CN) | discovery emission; reconstructible via `S4`'s DR *form* | **NOT RETAINED** | **high**: email-shaped and name-bearing (`MEASURED` boolean-only: email shape present) | none |
| certificate subject (human-readable) | implicitly via DR form + `codesign -dvvv` | **NOT RETAINED** | **high** | none |
| designated-requirement **expression** (form) | retained verbatim in `S4`; compared by `P18` | **ELIDED**; digest only | **high**: embeds leaf CN, email, team-id-shaped token (`MEASURED` boolean-only on the local DR capture) | `P18`/`P15` via slot −2 |
| designated-requirement digest (slot −2) | not separately named | retained (inside the retained `CodeDirectory`) | none (32-byte digest) | `P18`/`P15`, `P16` |
| team identifier | retained in `S4`; compared by `P18`; forbidden by `V-12` | **NOT RETAINED** (transient comparison only) | medium: organizational identifier treated as a privacy field by `V-12`/§10.3 | none directly; bound transitively by slot −2 |
| bundle identifier | retained in `S4`; `P18` | retained in `S4`/seal | none (reverse-DNS, non-personal) | `P18`/`P15` |
| `CMS-Signature` blob | inside the untracked bundle (never tracked) | **ELIDED**; exact digest recorded under its own name | **high if retained**: certificate chain, leaf CN, email | `P18`/`P15` (seal-time comparison only) |
| `signingTime` CMS authenticated attribute | inside the untracked bundle | **ELIDED** with CMS; not retained | low (timestamp) | none; later inspection unavailable (PR-7) |
| executable code region `[0, codeLimit)` | not retained | retained byte-exact | residual: absolute build path (pre-existing, PR-8) | code-slot re-verification (audit instrument) |
| `Contents/Info.plist` | not retained | retained | none (`MEASURED` in authority: 0 personal matches) | special slot −1 |
| `Contents/_CodeSignature/CodeResources` | not retained | retained | none (`MEASURED` in authority: 0 personal matches) | special slot −3 |
| `CodeDirectory` | not retained | retained | none | `sha256(CodeDirectory)` = re-sign-invariant identity |
| `Entitlements` blob (sealed payload) | not retained | retained | none | `S8`/B1 (`P8`/`P12`) |
| `DER-Entitlements` blob | not retained | retained | none | special slot −7 |
| seal manifest (`identity.json`) values | n/a | retained: member digests, elision digests, slot digests, derived signing values (no CN/email/name/team-id) | none under PR-5 | `P9`/`P11`, `P18`/`P15`, `P16` |
| run-ledger raw-discovery diagnostic hash | **permitted** by frozen L553–554 | **forbidden** (PR-3/PR-4) | **high** | none (forbidden) |
| run-ledger `S7`/`S9` commit SHA + disposition rows | permitted (`§4.4` L222, `§7.1` L317) | permitted (PR-4) | none | `P11`, `P5`/`P6` |

---

## 4. `P-MB-1`…`P-MB-18` closure table (for the revision run ledger)

**Where this lives.** The closure table is **not** embedded in the spec; §15.2 of the revision points to
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`, and the rows below are
the content of that table. Columns exactly:
`P-MB ID | ROOT CAUSE | REVISION CHANGE | STATUS | INDEPENDENT REVIEW RESULT`.

**Status legend.** `CLOSED_BY_REVISION` = a specified text change closes it (LANE-F
`UNCHANGED_LOCAL_FIX`, or `CHANGED_BY_NEW_ARCHITECTURE` with the local fix rewritten under A′).
`SUPERSEDED_WITH_REVIEWER_AGREEMENT` = A′ + the architecture authority supersede the defect's object
rather than patch it (`P-MB-1`'s whole rank assignment is replaced by the adjudicated order).
`STRUCTURALLY_ELIMINATED_BY_A_PRIME` = A′ removes the object of the defect. `NOT_CLOSED` = route
unspecified. **`STATUS` is the route the ledger must record; no row may be recorded `CLOSED` until the
revision text exists and is independently reviewed, so `INDEPENDENT REVIEW RESULT` is
`PENDING_INDEPENDENT_REVIEW` except where a prior independent lane already adjudicated the defect or its
route.**

| `P-MB ID` | ROOT CAUSE (one line) | REVISION CHANGE | STATUS | INDEPENDENT REVIEW RESULT |
|---|---|---|---|---|
| `P-MB-1` | `I-1` unsatisfiable for `S1`/`S2`/`S3`: `S2` renders from `S1` and consumes `S3`'s recorded value while all three share ordinal 2 (L199, L160, L93, L195). | Replace the rank assignment with the adjudicated A′ order (`{S0,S5}=0; {S1,S3,S4,S6}=1; {S2}=2; {S7}=3; {S9}=4; {S8}=5; {S11}=6; {S12}=7; {S10}=8; {S13}=9`), amend `§4.3`/`§3.4`/`§4.5`, and make the explicit edge table the sole graph of record. | `SUPERSEDED_WITH_REVIEWER_AGREEMENT` | Route adjudicated: LANE-F `CHANGED_BY_NEW_ARCHITECTURE`; architecture review §6.2 + §9 parent adjudication. Revision review `PENDING`. |
| `P-MB-2` | Second same-ordinal edge `S6 → S5` via `supersedes` (L199, L409, L456–457). | A′ order places `S5`=0, `S6`=1; LANE-F's alternative (raise `ord(S6)`, or narrow L201's "identity" clause) recorded. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX`; FR1 B2. Revision review `PENDING`. |
| `P-MB-3` | `V-4` not mechanically evaluable (28 of 41 consumer entries name things with no ordinal) and blind to the two real edges; `MC-5` false-`PASS` class (L693, L199–209). | Re-derive the ordinal check over the new rank set with a partitioned domain (node cells vs non-artifact cells) and explicit edge rows covering `S2←S1`, `S2←S3`, `S9←S7`, `S8←S9`, `S13←S9`; correct the tracked ledger's false `V-4` PASS. | `CLOSED_BY_REVISION` | Defect confirmed: FR4 B3, FR1 B3. Revision review `PENDING`. |
| `P-MB-4` | `→` carries two opposite senses: bytes-dependence (L200–201) vs creation order (L224, L237, L338). | One symbol for dependency and one for execution order; `→` forbidden or single-sensed; normalize all occurrences. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX`. Revision review `PENDING`. |
| `P-MB-5` | `S7`'s commit SHA has no resolvable home: `P11` (L288) and `§7.4` (L347–358) have no commit-object arm; `S7`'s cell (L97) and `N6c` omit `S10`. | Add `P11` arm (c) and `§7.4` branch (c) for commit-object identities read from the object database and reachable from a durable ref; name `S10` in `S7`'s cell and in `N6c`. **Load-bearing for A′**: the same amendment retires `S9`'s commit-SHA identity as well as `S7`'s. | `CLOSED_BY_REVISION` | Defect confirmed: FR1 B5; parent adjudication (architecture review §6.1, §8.1(2)) makes it load-bearing. Revision review `PENDING`. |
| `P-MB-6` | No candidate-identity/dedup rule and no multi-ruling precedence; `P1`'s "exactly one admissible candidate" unsatisfiable (L278, L421–425). | Declare a candidate identity (`policy_decision_id`), a canonical introducing commit, a dedup rule, and an exactly-one-admissible precedence; non-unique distinct candidates fail closed to B1. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX` (FR2 B-1 called it architectural; the parent adjudicated `P-MB-6` LOCAL, and the route is local). Revision review `PENDING`. |
| `P-MB-7` | The "no valid ruling" default has no representable lifecycle; `N1`'s fail-closed column (L159) contradicts `P2`/`§9.4`'s continue-and-apply-B1. | Make `S5` conditional/nullable; define the default as `resolved_branch = OD1_RETAIN`, `b1_mandatory = true`, lifecycle continues; align `N1`'s cell. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX`; FR2 B-2. Revision review `PENDING`. |
| `P-MB-8` | `STANDING` admitted by `P1`(ii) (L278) and forbidden by `§9.8` (L504–511). | Remove `STANDING` from `P1`'s admission text and from every vocabulary (fail closed until `OPEN-B2` is decided); `§9.8` remains the fail-closed treatment. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX`; FR2 B-3. Revision review `PENDING`. |
| `P-MB-9` | Zero candidates owns two codes (`ABSENT` L587 / `AMBIGUOUS` L591; `§12.2` L650 lists both); `NOT_PRIOR` L590 and `SCOPE_MISMATCH` L592 dead under `P1`'s filters. | One code per semantic condition: `ABSENT` = zero candidates, `AMBIGUOUS` = >1; give `NOT_PRIOR`/`SCOPE_MISMATCH` a reachable evaluation point or retire them with a written reachability argument; `§12.2` #2 becomes single-valued. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX`; FR2 B-4, FR4 B4. Revision review `PENDING`. |
| `P-MB-10` | `P16`'s permitted entitlement-key constant is never declared, so `OD-1(b)`'s value-level anti-widening control is uncomputable (L293, L459–461, L606, L656). | Declare `PERMITTED_ENTITLEMENT_KEYS` and `PROHIBITED_ENTITLEMENT_KEYS` with an authority citation, derived from the unchanged renderer / pre-existing frozen policy — **never** from the generation's own `S2` or the measured bundle; add the `§12.2` row. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX` (with the producer-election trap); FR3 MB-1, FR2 B-5. Revision review `PENDING`. |
| `P-MB-11` | Owner-authored `baseline_value` is nominally consumed by `P8`, which compares the literal constant; nothing binds them (L407 vs L285/L291). | **Delete** `baseline_value` from `§9.2` and its consumer cell (it duplicates a normative authority); B1's constant remains normative. | `CLOSED_BY_REVISION` | LANE-F `UNCHANGED_LOCAL_FIX`; FR3 MB-3. Revision review `PENDING`. |
| `P-MB-12` | `MACHINE` vs `MACHINE (Tier-1)` labels dishonest/inconsistent; `P7` uses an undefined third label; `V-11` unsatisfiable (L269–274, L278–296, L700). | Exactly two (or four, if `DOCUMENT_CHECK`/`NOT_OBSERVED` are separated as classes) defined labels with the "tooling exists today" test; relabel the resolver family and the verifier-measurement family as Tier-1; label `P7` consistently; new seal predicate's identity-equality arm Tier-0, binding arm Tier-1; repair `V-11`. | `CLOSED_BY_REVISION` | LANE-F `CHANGED_BY_NEW_ARCHITECTURE`; FR3 MB-4, FR4 B4. Revision review `PENDING`. |
| `P-MB-13` | `N8`/`§12.2` incomplete and direction-blind; prerequisite #10 vacuous; `P10`/`P18` have no prerequisite row; `TARGET_SAFETY_NOT_VALIDATED` has no producer (L647–658, L609, L163). | Insert A′'s required `§12.2` rows (verifier-constructed `O_EXCL` destination + removal of `--app`-style selection; projection + elision-digest computation re-read from the commit object; retained-projection personal-data scan); add rows for the supersession delta and signing-identity drift; give `TARGET_SAFETY` a named producer/home or delete the code; renumber and fix stale refs. | `CLOSED_BY_REVISION` | LANE-F `CHANGED_BY_NEW_ARCHITECTURE`; closeout §13. Revision review `PENDING`. |
| `P-MB-14` | `P9` cannot bind `S8`/`S9` to the artifact `N4` produced; no node/retained home carries the built bundle's identity; `S9`'s clause is self-referential (L286, L93, L332–333, L500–501, L651, L746). | **A′**: `N4a` writes into a verifier-constructed, `O_EXCL`, generation-scoped destination; `N4b` seals the privacy-reduced projection as commit `B` (`parent(B)=S7`); `S9` **is** the seal; `P9` is rewritten to bind to `B`'s commit SHA with no caller/producer path selecting the subject; per-file digest sets are derived at `N5` from `B`'s tree. Conditional on the `P9` rewrite and on `P-MB-5`. | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | Route adjudicated: LANE-F `STRUCTURALLY_ELIMINATED` (AC-1/AC-3/AC-4); architecture review §6, §9. Revision review `PENDING`. |
| `P-MB-15` | `§10.3` ledger loophole: forbids any raw-discovery digest in any tracked artifact (L552), then permits the (tracked) generation ledger to record one (L553–554), contradicting L542–543 and making `V-13` unsatisfiable. | PR-3 + PR-4: the ledger is inside the prohibition; the local diagnostic hash stays untracked; extend `V-13` to the ledger and to the discovery `signing` field class; reconcile the ledger's two roles. | `CLOSED_BY_REVISION` | Defect independently confirmed: FR4 B1 (`U-16` half open). Revision review `PENDING`. |
| `P-MB-16` | `§10.4` retains the designated-requirement **form** (which can embed the leaf CN) and the team identifier (L569–571) while the same subsection forbids exactly that (L572–573) and `V-12` (L701) forbids the team identifier. | **A′** replaces the form with its digest: derived values become the bundle identifier, slot −2 (Requirements digest), and the CMS-blob digest; `P18` drops the form arm and the team-identifier arm; PR-5/PR-6/PR-7 apply; `V-12` aligned. The C² rev-6 §28 "form" tension is recorded as an explicit supersession (PR-9). | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | Defect confirmed by FR4 B2; **parent adjudication reclassifies LANE-F's `UNCHANGED_LOCAL_FIX` to `STRUCTURALLY_ELIMINATED`**. Revision review `PENDING`. |
| `P-MB-17` | Residual `I-10`/`V-10` violations (`generation_applicability`, `decision_time`, `baseline_value`, `supersedes`/`superseded_by`, `superseded_value`, `owner_visible_delta`); `P17` uncoded; `S6` home/discrimination unspecified; producer-chosen generation identity remains an election channel (L399–419, L278, L93). | For each residual field: name a consuming predicate or delete the field. Give `P17`'s condition a code. Specify `S6`'s home and its discrimination from `S5`. Fix the generation identity before `N1` (or move the ruling-admission check after `N2`). A′ consumes its own fields by predicate (seal identity by rewritten `P9`; CDHash class by `P9`/`P18`; retention home by `P11` arm (c)/`§7.4` branch (c)). | `CLOSED_BY_REVISION` | LANE-F `CHANGED_BY_NEW_ARCHITECTURE`; parent adjudication (architecture review §9(iii)); FR2 B-6/B-7/B-8/B-9, FR4 B4. Revision review `PENDING`. |
| `P-MB-18` | Verification-instrument and record-honesty overclaims: `V-12` has no instrument; `V-14`–`V-16` are not static checks; `§14`'s `RC-D` "mechanical closures" rest on `V-11`/`V-7`; `§2.2` L74 assigns `N6`'s sub-stages to `N8`. | Apply §5's repair list (RH-1…RH-16): label every check's class, instrument `V-12`, re-derive `V-4`/`V-11`, condition vacuous checks, partition the `§13` preamble, fix `§2.2` L74, and correct the three false tracked-ledger records. | `CLOSED_BY_REVISION` | Defect confirmed: FR4 B5, FR1 U-3; closeout §18. Revision review `PENDING`. |

**Counts (partition of 18):** `CLOSED_BY_REVISION` **15** · `SUPERSEDED_WITH_REVIEWER_AGREEMENT` **1**
(`P-MB-1`) · `STRUCTURALLY_ELIMINATED_BY_A_PRIME` **2** (`P-MB-14`, `P-MB-16`) · `NOT_CLOSED` **0**.
**No group is dispositioned by omission.** The only lane-matrix deviation is `P-MB-16`, reclassified by
explicit parent adjudication; it is recorded here as `STRUCTURALLY_ELIMINATED`, not as LANE-F's
`UNCHANGED_LOCAL_FIX`.

---

## 5. Record-honesty repair list (frozen 774-line text)

Every item is a claim that cannot produce its stated result, a check whose method cannot yield its
expected value, or a false recorded result. `RH-n` is the anchor used by `P-MB-18`.

| # | Location (frozen lines) | Why it cannot produce its stated result | Smallest repair |
|---|---|---|---|
| `RH-1` | `V-4` L693 | Expected "zero violations" is falsified by the spec's own text: L93 makes `S2` the consumer of `S3`, and L199 puts both at ordinal 2, so `ord(consumer) > ord(consumed)` is false; and the rule is undefined for the 28 consumer entries that name predicates/boundaries with no ordinal. | Re-derive over the adjudicated rank order; partition the domain (node cells vs non-artifact cells); add explicit edge rows for both real edges and the A′ edges; add a tracking rule for edges not expressible as `§3.1` cells. |
| `RH-2` | `V-11` L700 | Expected "zero gaps" is unsatisfiable: `P17` (L294) and `P19` (L296) are `MACHINE` and have no `§11.1` code, and L619–621 explicitly declines `P19`'s code. | Replace with: every predicate names ≥1 reachable code **or** an explicitly enumerated deterministic result; enumerate the result set (do not leave it as an open category, or the disjunction passes vacuously). |
| `RH-3` | `V-12` L701; `§10.2` L531 | "Measured renderer read set" names no instrument; the check conflates a privacy scan with a field-set equality check; the "no team identifier" clause contradicts `§10.4` L569–570. | Split into a privacy-field scan and a render-input-closure check; name the instrument (`scripts/stage-b-render-entitlements.py:15–17,24` key extraction + set difference); align with PR-5. |
| `RH-4` | `§13` preamble L685–686 | Claims all 23 checks are "static, deterministic, read-only"; `V-14`/`V-15`/`V-16` require a resolver and an `S5`/`S6` instance, which `§12.3` L667–669 measures as non-existent. | Label every check's class (`DOCUMENT_CHECK` / `MACHINE_AVAILABLE_NOW` / `FUTURE_TIER1`) and state that `FUTURE_TIER1` checks were not executed. |
| `RH-5` | `V-14` L703, `V-15` L704, `V-16` L705 | Behavioural, not static: `V-14` constructs each `P2` trigger; `V-15` demonstrates `OWNER_RULING_AMBIGUOUS` reachability; `V-16` resolves `S5`/`S6` by `P11`'s external arm. No `S5`/`S6` instance exists (`docs/gates/gate0/rulings/` absent), so `V-16` is vacuous. | Reclassify as Tier-1 behavioural checks; condition `V-16` on an instance existing; mark all three not-executed today. |
| `RH-6` | `§14` `RC-D` L727 | Claims `V-7`, `V-10`, `V-11` make structural closures "mechanical"; `V-11` is unsatisfiable and `V-7` (L696) fails for `S13`, whose only consumer (L103) is "the retention and audit surface" — neither a predicate nor a governed boundary check. | Narrow the claim after `RH-2`; give `S13` a named governed consumer or restate `V-7`'s expected. |
| `RH-7` | `§11.1` heading L583 | "31 codes, one per semantically distinct fail-closed condition" is false: `ABSENT` (L587) and `AMBIGUOUS` (L591) both own the zero-candidate condition (`§12.2` L650 expects both for one observation); `NOT_PRIOR` (L590) and `SCOPE_MISMATCH` (L592) are dead under `P1`'s L278 filters; `BASELINE_ANCHOR_NOT_APPLIED` (L608) is unbound; `TARGET_SAFETY_NOT_VALIDATED` (L609) has no producer. | Replace the heading claim with a defensible distinctness statement and disposition every code (merge/retire/reachability argument/named producer). |
| `RH-8` | `§12.2` #2 L650 | Expected "0 ⇒ `OWNER_RULING_ABSENT`/`AMBIGUOUS`" is not single-valued — one observed outcome mapped to two codes. | Name exactly one code for the zero-candidate case. |
| `RH-9` | `§2.2` L74 | "`N8`'s three artifacts are ordered by three explicit sub-stages" is false: `N8` writes nothing (L166, L178–179); the sub-stages belong to `N6` (L184). | `s/N8/N6/`. |
| `RH-10` | `§15` L760–761 | The A′ revision adds `BUILD_OUTPUT_SEAL_NOT_FROZEN` (+1 code) and at least one check; `§15` requires naming what each addition replaces, and no code is replaced. | Record the `§15` exception (necessity + no replacement) in the revision ledger; do not silently exceed the budget. |
| `RH-11` | `V-20` L709 | The placeholder scan's own method text contains the literal tokens it scans for, so a literal scan self-hits. | Define the scanned surface/pattern to exclude `§13`'s own rows, or anchor the pattern to normative sections only. |
| `RH-12` | `V-21` L710 | Can only compare the four authorities whose blobs `§1.1` lists; the architecture-reset review (L29) and `COORDINATOR_STATE.md` (L32) are asserted byte-unchanged with no digest. | Add their blobs or state the coverage limit explicitly. |
| `RH-13` | `§14.2` L746 (`R10`), L748 (`LD-6`) | Stale descriptions: A′ gives the **projection** a durable home but not the raw bundle bytes, and `OD-9` remains owner-undecided; `LD-6`'s measured cause is a derivation-protocol/representation splice (architecture review §2.6), not a missing artifact. | Restate both: `R10` split into projection-resolved vs bundle-bytes-pending-`OD-9`; `LD-6` re-described with its measured cause. |
| `RH-14` | `§6` discharge L298–302; `§10.4` L576–577 | Claims `OD-C1` "resolved at the architectural policy level" and that no private value appears — true of the document, but `§10.4` as written can admit the DR form, and the tracked corpus already carries the personal value in 7 files (architecture review §8.2). | Narrow the claim to the specification document; record forward-only compliance and the standing 7-file finding as an explicit obligation. |
| `RH-15` | `§8` L367 | Typo "Scrarch bytes" in a normative row. | `s/Scrarch/Scratch/`. |
| `RH-16` | tracked spec-run ledger `run-20260920-gate0-recovery-evidence-dag-spec/ledger.md` §7.2 | Three **false recorded results**: `V-4` PASS (asserting the `S2`↔`S3` pair removed — L93 retains it); "Privacy scan … team identifier … PASS" (`§10.4` L569–570 retains the field); "Raw-discovery prohibition PASS" (`§10.3` L553–554 permits it). | Do **not** edit the historical ledger (preserve history). Record an explicit correction row in the **revision** ledger naming these three records and superseding them. |

**Not repaired because already accurate (no overclaim):** the `§3.4` counts (`RH`-checked: §3.1 14 nodes,
§4.1 9 stages, §6 19 predicates, §11.1 31 codes, `§13` 23 checks, 10 ordinal groups); `§11.2`'s refusal of
the false single-stage invariant; `§14` L718–719's "227-row matrix referenced, not copied"; `§9.5`'s
honest claim limit.

---

## 6. Completeness instrument (`CI-1`) — replaces `V-17`/`V-26`'s escape hatch

**Property required:** the instrument **cannot pass while any source finding is undispositioned**, and it
is a **set difference over the source comment lists**, never a literal-`P-MB` grep.

**Source lists (measured this session; counts are the instrument's expected cardinalities).** Extraction is
structural — parse each memo's finding/numbered-comment rows — and key each item by
`(memo path, section, anchor title text, ordinal within list)`, **not** by identifier.

| Source list | Items |
|---|---|
| final-review closeout — material blocker groups | 18 (`P-MB-1`…`P-MB-18`) |
| final-review closeout — non-blocking comments | 6 |
| `FR1` — material blockers / non-blocking items | 5 / 10 |
| `FR2` — material blockers / non-blocking items | 9 / 8 |
| `FR3` — material blockers / non-blocking items | 5 / 9 |
| `FR4` — material blockers / `U-1`…`U-19` rows / non-blocking comments | 5 / 19 / 6 |
| architecture review — `§6.3` amendment bullets / `§8.1` routed deps / `§8.2` standing finding / `§9` parent adjudications | 13 / 3 / 1 / 3 |
| `LANE-F` — classification rows / `AC-1`…`AC-5` new-defect items / cross-class rows | 18 / 11,5,6,6,6 / 9 |
| **this revision run — lane comment lists** | **`NOT_OBSERVED`** (run `lanes/` was empty at write time; must be enumerated before the instrument can run) |

**Algorithm.**
1. `F_source` := the union of the records above.
2. `D` := the revision ledger's disposition rows (`P-MB` rows plus explicit residual rows).
3. Require `F_source \ D = ∅` **and** `D \ F_source = ∅`; additionally require every `D` row to name a
   concrete spec anchor or an explicit `RETIRED` statement, and every grouped row to enumerate its member
   keys.
4. Report per-source counts; a count mismatch against the table above is itself a finding.
5. **Failure condition:** a non-empty complement blocks writing the closure table and blocks any `READY`
   disposition. This is a **revision-process gate**, not a runtime code, so it adds nothing to `§11.1`.

**Anti-grep property.** The instrument fails on: a renamed/renumbered finding; two findings merged without
a grouping row; a dropped non-`P-MB` item (the `FR` `U`-rows, non-blocking comments, `LANE-F` per-`AC`
new defects); and an invented disposition row. A literal-ID grep detects none of these.

**Honest limits.** (L1) It covers only **recorded** comments; an unwritten finding is invisible. (L2) The
extractor is **not implemented** — `CI-1` is `NOT_RUN` today and currently guarantees nothing. (L3) It
verifies that a disposition **exists**, never that it is correct or sufficient. (L4) Anchor-text keying is a
heuristic for identity; a silent rewrite of an anchor can defeat it. (L5) The old "complement empty, **or
reported**" escape (L706) must be **removed** for the 18-group table or the instrument can pass with an
undispositioned finding (v2 `V-26` retains the escape — finding N-2). (L6) It requires a **frozen** revision
input; running it against a concurrently-mutated worktree is meaningless (§7 E-1).

---

## 7. Findings

**E-1 (material, process) — the worktree spec was mutated mid-session by a concurrent writer.**
`git status --porcelain` at my first action showed no modified tracked file; later the spec showed `M` with
blob `08fdcf80899af88e05ca1245a09551a06c6169f8` / 1159 lines while `HEAD` stayed `edfbd67…`. My subject is
the frozen `HEAD` blob `33278b3b…` / 774 lines, and I verified that blob's content line-for-line against my
read. **Consequence:** no lane can fill `INDEPENDENT REVIEW RESULT` from a moving worktree; the revision
must be committed/frozen, and `CI-1` must run against that frozen blob. `HEAD` and both `main` refs are
unchanged.

**E-2 (`P-MB-15` / FR4-B1) — the raw-discovery ledger loophole is real and is closed by PR-3/PR-4.**
Frozen L552 forbids a raw-discovery digest in any tracked artifact; L553–554 permits "the generation's
ledger" to record one; the ledger is elsewhere a tracked value home (L222, L317, L767–768). `V-13` (L702)
is unsatisfiable on a run that used the permission. The rule set makes the ledger disposition unambiguous.

**E-3 (`P-MB-16` / FR4-B2) — signing identity vs the hard prohibition is real; A′ eliminates the object,
and this lane tightens the authority's retention list.** `MEASURED` (boolean-only) on the preserved local
fixture: the designated-requirement capture contains a `subject.CN` slot, an email-shaped token, and a
10-character uppercase parenthesized token; `host-discovery.json` carries a `signing` object with a
`common_name` whose value has email shape. **No value was transcribed.** The architecture authority lists
the team identifier among the seal's re-read values; PR-5 permits only the transient re-read and refuses
retention, with `P18`'s team-identifier arm deleted and reachability preserved via slot −2.

**E-4 — the two elided blobs and their digests.** Requirements → `CodeDirectory` special slot −2
(self-anchored; re-checkable against the retained `CodeDirectory`). CMS → digest recorded in the seal
manifest, not self-anchorable, bound only by the measurement-time derived-value comparison. **Naming
correction:** the architecture authority calls this a "certificate-subject digest"; the retained value is
`sha256(CMS-Signature blob)`, a digest of the whole blob, not of the subject. Recording it under its own
name (as v2 §11.4 does) avoids asserting a semantic the retained bytes cannot support. Later semantic
inspection of both elided blobs — expression, certificate chain, leaf CN, email, `signingTime` — is
**unavailable by design** (PR-7).

**E-5 — historical finding coverage remains accurate.** `RC-A`…`RC-E`, `MC-1`…`MC-5`, `N-12` keep the
meanings their sources give them (independently re-verified by FR4 §4.1 and re-read here against the
architecture-reset review and `LANE-F`); `§14` L718–719's "227-row matrix referenced, not copied" matches
`LANE-F`'s stated total. Unreachable residuals are named (`§14.2`: `C5`-half, `R6`, `R7`, `R10`, `R12`,
`LD-6`), and must stay named: `R10` must be **restated** because A′ resolves the projection's home while
the raw bundle's home remains pending `OD-9`, and `LD-6` must be re-described with its measured cause
(RH-13).

**E-6 — cross-lane adjudication divergences, recorded (not disputed).** FR2 classified `B-1`/`B-2`
(`P-MB-6`/`P-MB-7`) `ARCHITECTURAL_DEFECT`; the parent adjudicated both `LOCAL` and LANE-F routed them
`UNCHANGED_LOCAL_FIX`. The parent closeout is authoritative for the closure table. `P-MB-14` remains the
single `ARCHITECTURAL_DEFECT`; `P-MB-16` is reclassified to `STRUCTURALLY_ELIMINATED` by parent
adjudication.

**E-7 (conformance observations on the in-progress v2 revision, blob `08fdcf80…`, 1159 lines — an
unstaged, concurrently-mutated worktree; NOT a review and NOT a certification).** v2 already implements
the §11.3 ledger prohibition, the §11.4 derived-value table (team identifier not retained; CMS digest named
for what it is), the §11.5 "unavailable by design" statement, the §7.4/§7.5 two-class re-verifiability, the
§7.9 home-path residual disclosure (206 tracked files, measured at its base), the per-check class labels in
§14, the §15.2 ledger pointer, and a closure item for each of `P-MB-1`…`P-MB-18` in §1.2. Concrete
record-honesty defects remain in that state:

| # | v2 location | Defect | Smallest repair |
|---|---|---|---|
| N-1 | §3.4 (`v2` L174) and §14 (`v2` L1043) | Declares `V-1`…`V-28` / **28** verification checks, while §14's table contains **30** rows (`V-1`…`V-30`). A declared-count vs actual-count contradiction — the revision-1 count-claim class re-created. | Set both to 30 (or fold `V-29`/`V-30` into the `FUTURE_TIER1` list without separate ordinals). |
| N-2 | §14 `V-26` (`v2` L1074) | Expected "complement empty **or reported**" — a non-falsifiable escape: the instrument can pass while a finding is undispositioned. | Require `complement empty` for the 18-group table; keep "or reported" only for lists explicitly declared out of scope. |
| N-3 | §14 `V-25` (`v2` L1073) | Method ("no check states an expected result its method cannot produce") is a judgment over prose, not a deterministic `DOCUMENT_CHECK`; as labelled it cannot be mechanically executed. | Reclassify as a review obligation, or reduce it to the enumerable sub-checks (declared counts equal counted rows; no check requires a Tier-1 component while labelled `DOCUMENT_CHECK`). |
| N-4 | §11.4 (`v2` L863) | "A signing identity participates in **exactly one** governed check (`P15`)" is contradicted by its own table, which names `P11`, `P15` and `P16` as consumers (`v2` L869–871). | State the actual set of consuming predicates. |
| N-5 | §14 `V-21` (`v2` L1069) | Scans for a `STANDING` token and for field-class names; the tracked specification itself contains both, so the scan's declared surface ("new tracked evidence") self-hits unless the specification is excluded. | Define the scanned surface and exclude the specification, or scan only generation-artifact paths. |
| N-6 | §15.2 (`v2` L1115–1119) | Points at `…/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`, which **does not exist** at this write time (the run directory contained only an empty `lanes/`). A `READY` disposition cannot rest on an absent table. | Write the ledger with the §4 table before any `READY` disposition; the spec must not assert a disposition that does not exist. |
| N-7 | §11.2 (`v2` L838–840) | Replaces the eight named `roots.*` keys with "the eight `roots.*` keys the renderer reads" — a self-referential description. A closed set must be enumerated; otherwise the closure check must extract it from the renderer and can silently follow a renderer change. | Enumerate the eight key names normatively (PR-2), keeping the renderer reference as the derivation basis. |

**E-8 — `CI-1` cannot run today.** The revision ledger does not exist (E-7/N-6), the extractor is not
implemented (L2), and the revision-run lane comment lists are not enumerable while `lanes/` is empty. The
completeness property the parent requires is therefore **specified but not yet demonstrated**.

**E-9 — no runtime `PASS` is claimed by this lane.** No generation was executed; no probe, build, sign, or
network call was made.

## 8. `NOT_OBSERVED` items

- **The revision's final content and identity** — the worktree revision is unstaged and changed during the
  session (blob observed once as `08fdcf80…`); E-7's observations are time-stamped to that blob only.
- **The revision run ledger and its closure table** — absent at write time.
- **`CI-1` execution result** — instrument not implemented and not run.
- **Independent re-derivation of bundle-level measurements** (`CDHash`, superblob layout, slot tables,
  blob sizes, `CodeResources` emptiness, tracked-file counts) — inherited from the architecture authority
  and `LANE-A`…`LANE-F`, which measured them; this lane independently measured only: the renderer's
  consumed key set (`scripts/stage-b-render-entitlements.py:15–17,24`), boolean/shape properties of the
  local designated-requirement and discovery captures (no values), the frozen-blob identity and line
  anchors, and the v2 count checks in E-7.
- **`OD-9` and `R10`** — owner-undecided; this lane takes no owner decision.
- **Whether any future verifier implementation can supply the seal surfaces** — no probe run.

## 9. Attestation

| Item | Status |
|---|---|
| Files written | exactly one (this memo) |
| Spec / audits / contracts / plans / code / tests / schemas / scripts / `COORDINATOR_STATE.md` / `main` | **UNCHANGED** by this lane (the worktree spec `M` state pre-existed this lane's write and was produced by another writer; this lane read it but never wrote it) |
| Git writes | **NONE** (no `add`/`commit`/`push`/`reset`/`clean`/`checkout`) |
| Build / sign / `codesign` mutation / `swift build` / live probe | **NONE** |
| Network / provider call / model download / dependency install | **NONE** |
| Protected media touched | **NONE** |
| Nested delegation | **NONE** |
| Owner decisions taken | **NONE** |
| Personal value transcribed | **NONE** — only field names and boolean/shape properties |
| Runtime `PASS` claimed | **NONE** |
| Effective model/reasoning | `deepseek-official` / `deepseek-flash` / `high` — **VERIFIED** (§1) |
| Primary output | this memo — `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/LANE-E-completeness-pmb-closure-privacy-record-honesty.md` |

**VERDICT: `LANE_E_COMPLETE`**
