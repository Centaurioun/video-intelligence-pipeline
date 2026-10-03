# LANE-B — owner-ruling contract, no-ruling default, B1, entitlement allowlist

Lane `LANE-B-owner-ruling-default-b1-allowlist` · run `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**WRITE MODE: `REVIEW_ONLY`** · exactly one file written (this memo). No spec/audit/contract/plan/code/test/schema/script/`COORDINATOR_STATE.md`/`main` edit. No git write, no build, no sign, no probe, no network, no nested delegation.
Scope: `P-MB-6`…`P-MB-11`, `P-MB-17` (owner-ruling part), FR2 `B-1`…`B-9`, `H-A`…`H-D`.

## 0. Subject identity (verified)

| Item | Required | Observed | Match |
|---|---|---|---|
| `git rev-parse HEAD` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | YES |
| Branch | — | `controller/gate0/portfolio-v1` | — |
| Spec **blob** (assigned subject, rev 1) | `33278b3b60f2a918cf8143a41503a16d08d0e675` | `33278b3b…` (`git ls-files -s` index entry; present in object DB, 66828 B) | YES |
| Spec rev-1 sha256 | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | `ffdfd853…` (recorded at turn start; `git cat-file -p 33278b3b \| shasum -a 256` = same) | YES |
| Spec rev-1 lines | 774 | 774 | YES |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3…` (`main` = `origin/main`) | YES |
| C² spec blob | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6…` | YES |
| Renderer blob | unchanged renderer | `77451d264f37d0290175bedacfe7c090371760a8`, sha256 `99ec79d5c9346ca6611db244219e23226495e938bd7eae8d194bb502bea93fec` | — |
| Effective model / reasoning | `deepseek-official` / `deepseek-flash` / `high` | `/Users/yusuf/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}` | YES (config-level; see §8) |

All line numbers in §3–§5 are **1-based lines of blob `33278b3b`**, re-verified by `git cat-file -p 33278b3b | sed -n "<n>p"`.

---

## 1. VERDICT

**`VERDICT: LANE_B_COMPLETE`** — the revision-1 owner-ruling defects are confirmed, and the repair is fully
specified in §3. One **lane-hygiene event** must be escalated (§2): the spec worktree was rewritten by a
concurrent writer **twice during this lane**, so revision 1 was frozen only in the object DB, not in the
worktree. All §3–§5 citations are anchored to blob `33278b3b` and remain reproducible; §6 records a
point-in-time snapshot of the successor revision with its transient identities.

---

## 2. ESCALATION — spec mutated mid-lane by a concurrent writer

| Time (UTC) | Spec blob id | sha256 | Lines | `git status` | Object DB |
|---|---|---|---|---|---|
| turn start | `33278b3b…` | `ffdfd853…` | 774 | clean | present |
| mid-lane | `08fdcf80…` | `2e6d3125…` | 1159 | ` M` | **ABSENT** |
| 12:46:33 | `3b591855…` | `462faafc…` | 1019 | ` M` | **ABSENT** |

- At turn start the worktree file was **byte-identical** to blob `33278b3b` (`git status` clean for that path). Every read in this lane returned 774-line revision-1 content; all quoted lines verify against the blob.
- A concurrent writer then replaced the file with a "REVISION 2" rewrite (1159 lines), and again with a 1019-line state. Both intermediate states are **unstaged and not in the object DB**, so they are **not independently re-verifiable**, and my observations of them are transient (§6).
- Consequence for the parent: **a review of this path in the shared worktree is not reproducible while a writer is active.** A fresh review lane must be run against a **frozen, staged or committed** revision, from a declared blob id — not against the working tree. This is the `AGENTS.md` rules 23/24 boundary (one writer per path) being crossed from the coordinator side.

---

## 3. NORMATIVE FRAGMENT (ready-to-merge) — replaces §9.2–§9.4 and §11.1's owner-ruling rows of blob `33278b3b`

### 3.1 Candidate identity, dedup, canonical commit — numbered normative steps

**R-0 (Generation-identity binding; prerequisite for `P1`).** The generation identity is **verifier-derived**, not producer-authored: `generation_id := sha256(S0_commit_sha ‖ AUTHORITY_PATH_DIR ‖ <generation ordinal at that authority path>)`, computable **only from inputs that exist strictly before `S0`**. The derivation is computed at `N1`, independently re-derived at `N5`, recorded in `S11`, and **echoed** in `S3`. No field of `S3` may be the origin of the value.
*Why:* `P1` is evaluated at `N1` while `S3` is written at `N2`; if the identity were producer-authored the producer could choose an identity that a pre-`S0` ruling names, electing that ruling's branch (`MC-3` E-i). R-0 is what makes `P2`'s "no generation-authored field can select the weaker branch" supportable.

**R-1 (Authority constants).** `AUTHORITY_PATH_DIR := docs/gates/gate0/rulings/` and `AUTHORITY_PATH(id) := AUTHORITY_PATH_DIR + "<RULING_ID>.md"`. §9.1 of revision 1 states only the *template* `docs/gates/gate0/rulings/<RULING_ID>.md`; enumeration needs the directory as a separate constant.

**R-2 (Commit range).** `RANGE := { c : c is a strict ancestor of S0's commit }`.

**R-3 (Appearance).** An appearance is `(c, p, b)` with `c ∈ RANGE`, `p ∈ AUTHORITY_PATH_DIR`, `b = blob at c:p`. Enumeration is over **appearances**, not over commits.

**R-4 (Parse).** Each `b` carries exactly one canonical-JSON block (§9.1). `id(b) := b.policy_decision_id`. Appearances are grouped by `id`.

**R-5 (Canonical introducing commit / candidate identity).** `c*(id)` is the **unique** appearance commit for `id` that is an ancestor-or-equal of **every other** appearance commit for `id`. If no unique minimum exists (two incomparable first appearances, reachable after a merge), the candidate fails closed as `OWNER_RULING_AMBIGUOUS`. **No `git rev-list` ordering, no commit date, and no `S3`-echoed commit may break the tie.**

**R-6 (Byte-unchanged descendant appearance is not a new candidate).** Any number of descendant appearances of `id` with identical `b` collapses to the one candidate `(id, c*(id), b*(id))`. Byte-unchanged appearance creates no ambiguity.

**R-7 (Divergent blob).** A descendant appearance of `id` with `b ≠ b*(id)` means one identity carries two byte objects. The candidate is **ill-formed** and resolution fails closed as `OWNER_RULING_AMBIGUOUS` (identity stability: a changed ruling must mint a new `id` and record `supersedes`).

**R-8 (Revocation records are not candidates).** `REVOKED := { a.revocation_ref : appearance a, a.revocation_ref ≠ none }`. Any appearance whose `id ∈ REVOKED` is a **revocation record**: never a candidate, dereferenced by `P15` only.

**R-9 (Admission filter — generation scope).** An appearance is an **admissible candidate** iff `generation_applicability == generation_id` (R-0) and it is not a revocation record (R-8). There is **no `STANDING` arm**; there is **no `scope` token**.

**R-10 (Applicability of spec/plan).** Additionally require `applicable_spec == S3.applicable_spec_blob` and `applicable_plan == S3.applicable_plan_blob`. A mismatch makes the artifact **non-admissible** (it governs a different spec/plan) and produces **fewer** candidates — never a distinct failure code.

**R-11 (Count and outcome).** `n := |{ distinct id : admissible }|` after R-5–R-10.
`n = 0` ⇒ `OWNER_RULING_ABSENT`; `resolution_state := NO_RULING_DEFAULT`; `resolved_branch := OD1_RETAIN`; `b1_mandatory := true`; **lifecycle continues**.
`n = 1` ⇒ apply the §3.4 checks; any failure ⇒ `OD1_RETAIN` default; all pass ⇒ `resolution_state := RULING_RESOLVED` and the branch follows `od_1_reading`.
`n ≥ 2` ⇒ `OWNER_RULING_AMBIGUOUS` ⇒ **terminal** `FAIL_CLOSED_AMBIGUOUS`.

**R-12 (Precedence / successor detection).** A candidate whose `supersedes` or `superseded_by` names an `id` that is **also admissible for this generation** loses uniqueness ⇒ `OWNER_RULING_AMBIGUOUS`. A successor appearing **only** in commits after `S7` (see R-13) ⇒ `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`. There is **no "latest wins"** and no producer tie-break.

**R-13 (Post-freeze detection domain).** At `N5` the verifier re-enumerates the authority path over `{ c : c is a descendant of S0's commit } ∩ { c : c is an ancestor-or-equal of the evaluation commit }` and fails `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` when an appearance there changes the resolved `id`, the blob, or a branch token. (Revision 1 states no domain for "later", so the code has no inputs.)

### 3.2 Ruling-artifact field table (no unconsumed field)

| FIELD | MEANING | REQUIRED | CONSUMER_PREDICATE |
|---|---|---|---|
| `policy_decision_id` | stable ruling identity; **the candidate identity** | yes | `P1` (R-5 identity, R-6/R-7 dedup key), `P5` (one-shot consumption) |
| `authority` | owner act as recorded in the authoring commit; non-empty | yes | `P17` (non-empty test) → `OWNER_RULING_NOT_EFFECTIVE` |
| `decision_time` | instant the decision was taken | yes | `P15`: `decision_time ≤ evaluation_instant`, and `decision_time < expires_at` when non-null → `OWNER_RULING_NOT_EFFECTIVE` |
| `expires_at` | validity end; `null` = no expiry (unconditional) | yes (may be `null`) | `P15` at `N1` **and** `N5` → `OWNER_RULING_NOT_EFFECTIVE` |
| `decision` | effectiveness state | yes | `P15` (`= ALLOW` required) → `OWNER_RULING_NOT_EFFECTIVE` |
| `generation_applicability` | the generation identity this ruling governs | yes | `P1` admission filter (R-9) |
| `od_1_reading` | branch selection `a` \| `b` | yes | `P1` (vocabulary membership), `P14` (coherence), the branch resolver |
| `baseline_policy` | `RETAIN_AND_APPLY` \| `SUPERSEDED` | yes | `P14` |
| `supersession_permitted` | `YES` \| `NO` | yes | `P14` |
| `supersedes` | the ruling this one retires, or `none` | yes (may be `none`) | `P1` (R-12), `P10` (`S6.supersedes == S5.policy_decision_id`) |
| `superseded_by` | the ruling that retires this one, or `none` | yes (may be `none`) | `P1` (R-12); `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` (R-13) |
| `revocation_ref` | revoking `<RULING_ID>` or commit, or `none` | yes (may be `none`) | `P15` dereference → `OWNER_RULING_NOT_EFFECTIVE`; R-8 excludes the target from candidacy |
| `applicable_spec` / `applicable_plan` | blob identities of the governed spec and plan | yes | `P1` admission filter (R-10) → contributes to `n = 0` ⇒ `OWNER_RULING_ABSENT` |
| `superseded_value`, `replacement_value`, `owner_visible_delta`, `historical_value_retained` | the `OD-1(b)` supersession record | yes **under `OD-1(b)`** | `P10` → `OWNER_RULING_SUPERSESSION_INCOMPLETE`, `SUPERSESSION_DELTA_INVALID` |

**Removed, with reasons.**
- `scope` — **delete.** Under `GENERATION_SCOPED_ONLY` the declared union `generation_id | STANDING` is a one-member type token; it is not normative (`I-10`, L262) and `P1`(ii) (L278) demanded an *equality* that the token could never satisfy. `generation_applicability` carries the identity (revision 1 L411: the field carrying identity was named by **no** predicate).
- `baseline_value` — **delete.** Confirmed safe (§3.7).

**New, in `S3` only (not in the ruling artifact).** `resolution_state ∈ {RULING_RESOLVED, NO_RULING_DEFAULT}`, consumed by `P3` echo agreement.

### 3.3 Closed vocabularies (no `STANDING` anywhere)

`od_1_reading ∈ {a, b}` · `baseline_policy ∈ {RETAIN_AND_APPLY, SUPERSEDED}` ·
`supersession_permitted ∈ {YES, NO}` · `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}` ·
`resolution_state ∈ {RULING_RESOLVED, NO_RULING_DEFAULT}` (echo only) ·
`resolved_branch ∈ {OD1_RETAIN, OD1_SUPERSEDE}` with
`OD1_RETAIN ⇔ (od_1_reading = a ∧ baseline_policy = RETAIN_AND_APPLY ∧ b1_mandatory = true)` and
`OD1_SUPERSEDE ⇔ od_1_reading = b`. An unknown token is a fail-closed condition, never a silent default.
**`OD1_RETAIN` is defined here**: in revision 1 it occurs exactly once (L279), is in no vocabulary, and is
not inferable except from §9.4's prose.

`blank` — the token `STANDING` is deleted from: `scope`'s vocabulary (L416), `P1`(ii) (L278), `P5` (L282),
`expires_at`'s rule (L402), `generation_applicability` (L411), and `OWNER_RULING_SCOPE_MISMATCH` (L592, itself
deleted). §9.8 (L504–511) is restated as a **decided** ruling: `OPEN-B2 = GENERATION_SCOPED_ONLY`;
`STANDING` rulings are inadmissible and unreachable, not "forbidden until decided".

### 3.4 Ruling artifact — exact value of `S3`'s echo when there is no ruling

`S3.ruling_echo` is a **closed tagged union**; the block is always present and non-empty, so `S3` keeps its
unconditional "echoed ruling reference" content (L93) while `S5` becomes conditional.

```
RULING_RESOLVED:
  { "resolution_state": "RULING_RESOLVED",
    "authority_ref": "docs/gates/gate0/rulings/",
    "policy_decision_id": "<RULING_ID>",
    "repository_path": "docs/gates/gate0/rulings/<RULING_ID>.md",
    "canonical_commit_id": "<c*>", "canonical_blob_id": "<b*>",
    "od_1_reading": "a" | "b" }

NO_RULING_DEFAULT:
  { "resolution_state": "NO_RULING_DEFAULT",
    "authority_ref": "docs/gates/gate0/rulings/",
    "policy_decision_id": "none", "repository_path": "none",
    "canonical_commit_id": "none", "canonical_blob_id": "none",
    "od_1_reading": "a" }
```

`P3` requires the echo to equal the verifier's independent resolution in **every** field, including
`resolution_state`; a producer writing `NO_RULING_DEFAULT` while an admissible ruling exists is
`OWNER_RULING_BRANCH_CONFLICT` → `OD1_RETAIN`.

### 3.5 Graph / lifecycle changes

| Revision-1 site | Required change |
|---|---|
| §3.1 `S5` row (L95) | "Created at" → *referenced only when `resolution_state = RULING_RESOLVED`; **ABSENT (nullable) otherwise*** |
| §3.1 note (L112–113) | `S6` conditional **and** `S5` conditional; **always-present node count = 12**, declared = 14 |
| §3.4 L141 | "Nodes always present \| **12** (`S5`, `S6` conditional)" |
| §4.1 `N1` row (L156, L159) | Header "Fails closed on" → "Fail-closed outcome". `N1` **writes `S4` and does not abort** on the `OD1_RETAIN` default; only `OWNER_RULING_AMBIGUOUS` is terminal at `N1` |
| §4.5 (L236) | `S5` shown as conditional |
| `I-5` (L257) | "Every security-branch selector, **when present**, has in-edges only from owner nodes; the fail-closed default is a **normative verifier constant**, not an artifact" |

`N1` must not abort on the default: `N1` writes `S4`, and `S7`/`N4`/`S8`/`P8` are downstream, so an abort at
`N1` makes B1 **unevaluable on the default path** — the defect FR2 `B-2`/`H-D.2` names.

### 3.6 Owner-ruling failure codes (`CODE \| ONE SEMANTIC CONDITION \| EVALUATED_AT \| REACHABLE_BECAUSE \| RESULTING_BRANCH`)

| CODE | ONE SEMANTIC CONDITION | EVALUATED_AT | REACHABLE_BECAUSE | RESULTING_BRANCH |
|---|---|---|---|---|
| `OWNER_RULING_ABSENT` | `n = 0` admissible candidates for this generation | `N1`, `N5` | the authority path may hold no ruling, or only rulings naming other generations | `OD1_RETAIN` |
| `OWNER_RULING_AMBIGUOUS` | the admissible candidate count is not exactly one: `n ≥ 2`, or no unique canonical commit (R-5), or one `policy_decision_id` carrying divergent blobs (R-7) | `N1`, `N5` | two owner acts can name one generation; a canonical identity can be rewritten; a merge can introduce the same identity on two incomparable branches | `FAIL_CLOSED_AMBIGUOUS` |
| `OWNER_RULING_UNRESOLVABLE` | the echoed `(commit_id, repository_path)` of the resolved candidate does not resolve in repository history | `N1`, `N5` | the echo is producer-written and may name a non-existent commit or path (subject distinct from `EVIDENCE_REFERENCE_UNRESOLVED`, which is a package reference at `N5`/`N6c`/`N7`) | `OD1_RETAIN` |
| `OWNER_RULING_DIGEST_MISMATCH` | the echoed `canonical_blob_id` ≠ `sha256` of the bytes at the verifier-selected `c*` | `N1`, `N5` | the echo is producer-written and can disagree with independently re-read bytes | `OD1_RETAIN` |
| `OWNER_RULING_NOT_EFFECTIVE` | the unique admissible candidate is not an effective `ALLOW` authorization for this generation: `decision ≠ ALLOW`, **or** `expires_at ≤ evaluation_instant`, **or** an effective revocation is dereferenced, **or** `authority` is empty, **or** `decision_time > evaluation_instant`, **or** (`expires_at ≠ null` ∧ `decision_time ≥ expires_at`) | `N1`, `N5` | every sub-trigger is an owner-authored field value and each is constructible | `OD1_RETAIN` |
| `OWNER_RULING_ALREADY_CONSUMED` | the resolved `policy_decision_id` was consumed by a **different** committed generation | `N1` pre-check, `N6c`, `N7` | a prior committed generation's record may carry the same id | `OD1_RETAIN` |
| `OWNER_RULING_BRANCH_CONFLICT` | the `S3` echo (reference or branch token) ≠ the verifier's independent resolution, **or** `P14` token coherence fails | `N1`, `N5` | the echo is producer-written; the three branch fields can be mutually contradictory | `OD1_RETAIN` |
| `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` | an authority-path appearance in the R-13 domain changes the resolved `id`, blob, or a branch token | `N5` | owner acts can land after commit `A`; the domain is now defined, so the check has inputs | `OD1_RETAIN` |
| `OWNER_RULING_SUPERSESSION_INCOMPLETE` | `od_1_reading = b` but the §9.4(2)–(4) supersession record is incomplete | `N1`, `N6b` | a `b` ruling can be authored with no valid `S6`/delta | `OD1_RETAIN` |

`RESULTING_BRANCH` semantics: `OD1_RETAIN` = **continue**, `resolved_branch := OD1_RETAIN`,
`b1_mandatory := true`. `FAIL_CLOSED_AMBIGUOUS` = **terminal**: the generation produces no `S7` and no package
and records the code. Note this table lists **failure** outcomes only; a valid `b` ruling with all five §9.4
prerequisites satisfied is `OD1_SUPERSEDE` and is not a failure, so it does not appear here.

**Redeclared / removed codes (reachability argument).**
- `OWNER_RULING_NOT_PRIOR` (L590) — **REMOVE.** R-2 restricts `RANGE` to strict ancestors of `S0` *by construction*; a non-prior appearance is never enumerated, so it produces fewer candidates, never a candidate failing this check. A generation-authored echo naming a non-prior commit is `OWNER_RULING_UNRESOLVABLE`/`OWNER_RULING_DIGEST_MISMATCH`.
- `OWNER_RULING_SCOPE_MISMATCH` (L592) — **REMOVE.** R-9's generation filter makes a ruling for another generation simply non-admissible, which reduces `n` toward `OWNER_RULING_ABSENT`. Under `GENERATION_SCOPED_ONLY` there is no admissible `STANDING` class for the code's second disjunct to denote. (Revision 1 L121–125 records that the `U-6` remediation replaced reference-resolution with enumeration — which is precisely what removed this code's reachable path.)
- `OWNER_RULING_ABSENT` (L587, "no ruling resolvable"): **redeclare** as `n = 0` after R-9/R-10, so it no longer overlaps `AMBIGUOUS`.
- `OWNER_RULING_AMBIGUOUS` (L591, "zero, or more than one"): **redeclare** as "not exactly one **after dedup**" (R-11). The zero case belongs to `ABSENT` alone.
- `OWNER_RULING_UNRESOLVABLE` (L588): **redeclare** onto the echoed reference (an enumerated candidate's commit/path always resolves by construction, so the revision-1 wording has no inputs).
- `OWNER_RULING_NOT_EFFECTIVE` (L593): **redeclare** to include the two `decision_time` bounds and `authority` emptiness.
- `P2`'s trigger list (L279): **delete** `not-prior` and `scope-mismatched` (dead), and replace the undefined trigger `stale` (matches no §11.1 code) with "expired at either evaluation instant" (`OWNER_RULING_NOT_EFFECTIVE`).
- Code-count deltas: `31 − 2 = 29` in this lane's scope. Composed with A′'s `BUILD_OUTPUT_SEAL_NOT_FROZEN` (+1, owned by the A′/graph lane) the declared count is **30**. §3.4 L145, §11.1 L583, and the removal note at L619–621 must be updated together.

### 3.7 `P8` / `P16` / `P17` — predicate → outcome closure (revision 1 L285, L293, L294)

| Predicate | Condition | Outcome |
|---|---|---|
| `P8` (B1) | `sha256(S8) ≠ c6e5d058…` | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| `P16` | under `OD-1(b)`, a key of the verifier-derived `S8` ∉ `PERMITTED_ENTITLEMENT_KEYS` | `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| `P17` (a) | `applicable_spec`/`applicable_plan` ≠ this generation's `S3` blobs | candidacy filter R-10 → `OWNER_RULING_ABSENT` |
| `P17` (b) | `authority` empty | `OWNER_RULING_NOT_EFFECTIVE` |
| `P1` | `od_1_reading` ∉ `{a,b}` | `OWNER_RULING_BRANCH_CONFLICT` (`P14` coherence) |

`P17`'s `MACHINE` conditions currently map to **no** §11.1 code (revision 1 L294 vs the 31-row inventory
L587–617), so `V-11` (L700, "zero gaps") is unsatisfiable as written.

### 3.8 `baseline_value` — deletion confirmed safe

- **It is a parameterization channel for B1.** `P8` (L285) is a hard-coded digest equality and never reads the field; the field-table cell (L407) names `P8` as its consumer, which is a false consumption claim. `V-10` (L699) cannot detect it because it only checks that the named predicate *exists*.
- **Deleting it loses no consumer.** The branch token that actually selects behaviour is `od_1_reading` (consumed by `P1`/`P14`/the resolver) and `baseline_policy` (consumed by `P14`); both already have mechanical consumers. `baseline_value` contributed no decision.
- **The owner ruling fixes the value.** `OD-1(a)` + `OD-4` make the B1 byte object the verifier-derived entitlement extraction and make `c6e5d058…` normative authority. An owner-authored expected value could only *displace* that constant — the exact fail-open the constant exists to prevent.
- **What consumes the branch token instead:** `od_1_reading ∈ {a,b}` selects `OD1_RETAIN` vs `OD1_SUPERSEDE`; `baseline_policy` must equal `RETAIN_AND_APPLY` iff `od_1_reading = a`; `supersession_permitted` must be `YES` iff `od_1_reading = b`. No new consumer or field is required.

### 3.9 Entitlement allowlist — declared constants and authority

```
PERMITTED_ENTITLEMENT_KEYS = {
  "com.apple.security.app-sandbox",
  "com.apple.security.temporary-exception.files.absolute-path.read-only",
  "com.apple.security.temporary-exception.files.absolute-path.read-write",
}
PROHIBITED_NETWORK_ENTITLEMENT_KEYS = {
  "com.apple.security.network.client",
  "com.apple.security.network.server",
}
DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS = {
  "com.apple.security.temporary-exception.network.client",
  "com.apple.security.temporary-exception.network.server",
}
# if a single name is used, PROHIBITED_ENTITLEMENT_KEYS := the 4-key union of the two sets above
```

| Key(s) | Authority |
|---|---|
| the 3 permitted keys | `scripts/stage-b-render-entitlements.py:20` — `render()` returns **exactly** this dict, takes no mode/flag input (`:13`, `:20`); L6 also carries a home-directory literal in `FORBIDDEN` (**not transcribed**, lane privacy rule). C² §19 L922: "**MUST NOT CHANGE:** entitlement rendering (`scripts/stage-b-render-entitlements.py`)". C² §28 L1153–1155: preserve "a **byte-identical rendered entitlement policy**, produced by the unchanged renderer, which takes no mode input" and "**no outgoing or incoming network entitlement widening**". C² §7.1 item 2 (L266): "the complete signed entitlement inventory relevant to network authorization". |
| `com.apple.security.network.client`, `com.apple.security.network.server` | C² §7.1 item 3 (L267 — "absence of prohibited outgoing and incoming network entitlements (C2, C3)"); C² §28 L1155; `src/gate0/feasibility/macos_stage_b_verdict.py:88–90` (`PROHIBITED_NETWORK_ENTITLEMENT_KEYS`); `scripts/target-safety-validate.py:55–57` (`_FORBIDDEN_NETWORK_ENTITLEMENTS`); C² §15.3 N13 (L776 — "Entitlement widening"). |
| `com.apple.security.temporary-exception.network.client`, `…network.server` | C² §7.1 item 4 (L268 — "absence of any **documented applicable network exception entitlement** known to the approved platform contract"); `macos_stage_b_verdict.py:80–84` (`DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS`); C² §15.3 N20 (L778 — "A documented applicable network exception entitlement is present … C13"). |
| `com.apple.security.inherit` (also outside the permit set) | `src/gate0/feasibility/macos_stage_b_contract.py:78–81` `_ENTITLEMENT_INVARIANTS` requires `inherit = False`; enforced at `:212`. The renderer never emits it, so any occurrence violates the closed permit set. |

**Normative rules.**
1. `PERMITTED_ENTITLEMENT_KEYS` is a **security-policy constant**. It MUST NOT be defined as, derived from, or validated against the key set of the frozen `S2` or of the measured `S8`. Defining the permit set from the producer's own render output re-opens the producer-election channel `P16` exists to close. `S2`/`S8` are the **subjects** of the check; the constant is the **authority**.
2. The allowlist MUST NOT be inferred from the current signed/measured bundle. The bundle is `MEASURED` state, not authority.
3. Because the permit set is **closed**, the 4-key prohibited set is a **named diagnostic sub-denylist**, not a second authority: any key outside the 3 permitted keys is a violation, and the named list only classifies *which* widening occurred. Declaring only the 2-key subset (as revision 1's `P16` would allow) **under-declares** the C²-authoritative prohibited set.
4. `P16`'s authority sentence (L293: "the same closed constant the specification declares for the permitted entitlement keys") must be replaced by the literal name `PERMITTED_ENTITLEMENT_KEYS`, since no such declaration existed anywhere in the 774 lines (only references at L293, L459–461, L606, L656).

### 3.10 `B1 MODEL` statement

**B1 evaluates exactly this, and nothing else:**

```
B1  :=  ( sha256(S8) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4 )
```

- `S8` is the **verifier-derived** entitlement-extraction byte stream — `codesign -d --entitlements :-`, **stdout only**, defined as the leading-whitespace-stripped `<?xml`…`</plist>` slice plus one trailing newline — re-read from the **sealed** build output's commit tree (A′: `S9` = commit `B`), never from a caller-supplied subject and never from a producer-authored path.
- B1 is **mandatory** (`b1_mandatory = true`) on every path where `resolved_branch = OD1_RETAIN` — the no-ruling default, every single-candidate failure, and every `n = 0` outcome. (`n ≥ 2` terminates before B1.)
- Under `OD-1(a)` (SELECTED) B1 is the **governing** baseline condition and remains **ACTIVE**.
- **Generation-local reproducibility is strictly weaker.** `bytes(re-render) == S2` (§8 L371) proves only that the renderer is deterministic from the frozen snapshot. It proves nothing about the signed extraction's byte identity, and it is **never** a satisfier, substitute, precondition, or waiver for B1. Revision 1 already says this in prose (§8 L373–374); this fragment makes it predicate-level: no predicate may consume a reproducibility result as an input to `P8`.
- **No owner-authored field parameterizes B1.** With `baseline_value` deleted, the expected value is a normative verifier constant, the subject `S8` is verifier-derived, and the only owner-authored inputs are the *branch* selectors (`od_1_reading`, `baseline_policy`, `supersession_permitted`), which select the branch and never the value.

---

## 4. FINDINGS vs revision 1 (blob `33278b3b`) — each with the smallest correct repair

| # | Class | Line(s) | Defect | Smallest repair |
|---|---|---|---|---|
| F-1 | dead code | 590 | `OWNER_RULING_NOT_PRIOR` cannot fire: filter (i) (L278) excludes non-prior commits before candidacy | delete; see §3.6 |
| F-2 | dead code | 592 | `OWNER_RULING_SCOPE_MISMATCH` cannot fire: filter (ii) (L278) excludes other-generation artifacts before candidacy; `STANDING` is inadmissible | delete; see §3.6 |
| F-3 | overlapping codes | 587, 591 | zero candidates owned by **two** codes with two contradictory normative expectations (L650 "0 ⇒ ABSENT/AMBIGUOUS" vs L704 "0 and ≥2 ⇒ AMBIGUOUS") | `ABSENT` := `n = 0`; `AMBIGUOUS` := not-exactly-one **after dedup**; update L650 and L704 |
| F-4 | self-contradiction | 278, 282, 402, 403, 411, 416 vs 504–511, 658 | `P1`(ii) **admits** `STANDING` while §9.8 **forbids** it; `expires_at`'s rule and `generation_applicability` presuppose `STANDING` validity | delete every `STANDING` token; restate §9.8 as the decided `GENERATION_SCOPED_ONLY` ruling; drop §12.2 row #10 (L658) as moot |
| F-5 | unevaluable predicate | 278 vs 411 | `P1`(ii) requires equality against `scope` (a **type token** `generation_id \| STANDING`); the field carrying the identity, `generation_applicability`, is named by no predicate | delete `scope`; make R-9 read `generation_applicability == generation_id` |
| F-6 | sequencing / election channel | 278, 289, 93 | `P1` runs at `N1`; the generation identity is written in `S3` at `N2` and governed only by `P12` (uniqueness). A producer can choose an identity a pre-`S0` ruling names and elect that ruling's branch | **R-0**: verifier-derived identity from strictly-pre-`S0` inputs; `S3` echoes it |
| F-7 | non-representable default | 93, 95, 112, 113, 141, 159 | `S5` is unconditionally present and `S3` unconditionally carries "the echoed ruling reference", yet L279/L446–450 require continuation with **no** valid ruling | `S5` conditional; always-present = 12; `S3` echo gets the `NO_RULING_DEFAULT` arm (§3.4) |
| F-8 | abort-vs-continue | 156, 159 | `N1` is declared under "Fails closed on" with `OWNER_RULING_*`; `N1` writes `S4`, so aborting makes `S7`/`N4`/`S8`/`P8` impossible and B1 unevaluable on the default path | relabel the column; state explicitly that only `OWNER_RULING_AMBIGUOUS` is terminal at `N1` |
| F-9 | undefined symbol | 279 | `OD1_RETAIN` occurs exactly once, is in no vocabulary, and is only inferable from L448's prose | define in §3.3 as `od_1_reading = a ∧ baseline_policy = RETAIN_AND_APPLY ∧ b1_mandatory = true` |
| F-10 | unsupported absolute claim | 279 | "**No generation-authored field can select the weaker branch**" is falsified by F-6 | R-0; then the claim holds |
| F-11 | no candidate identity / dedup | 278, 421–422, 489 | enumeration is over `(path, commit)` **instances**, so one ruling persisting across `n` ancestor commits yields `n` candidates ⇒ permanent `AMBIGUOUS`; no rule selects the candidate's commit | R-5, R-6, R-7 |
| F-12 | no precedence rule | 421–425, 489, 409 | a history with two distinct rulings can never resolve; `supersedes`/`superseded_by` can never be exercised | R-12 |
| F-13 | unconsumed fields | 409, 407, 401, 411 | `supersedes`/`superseded_by` (claimed `P1`, `P4`), `baseline_value` (claimed `P8`), `decision_time` (claimed `P15`), `generation_applicability` (claimed `P1`) are consumed by nothing; `V-10` (L699) checks only that the named predicate **exists** | consume per §3.2 (`P1`, `P15`) or delete (`baseline_value`); strengthen `V-10` to require the predicate's **text** to reference the field |
| F-14 | false instrument claim | 418–419 | "Every required field has a named consumer … `V-9` checks it mechanically" — `V-9` (L698) counts failure codes; the field-consumer check is `V-10` (L699) | change `V-9` → `V-10` in L419 |
| F-15 | uncoded predicate | 294, 700 | `P17` is `MACHINE`; its conditions (spec/plan mismatch, empty `authority`) appear in **no** §11.1 row, so `V-11`'s "zero gaps" is unsatisfiable | route spec/plan mismatch to the R-10 candidacy filter; empty `authority` to `OWNER_RULING_NOT_EFFECTIVE` |
| F-16 | P4 premise error | 281 | "An owner act that changes a predicate input after `S7` … invalidates the anchor" — an authority-path owner act does not mutate `S7`'s immutable tree, so the anchor is not invalidated; the remedy (new generation) also contradicts the fail-closed **default** the same predicate should produce | scope anchor-invalidation to owner acts changing an **anchored** artifact (`S1`–`S4`); route authority-path changes to `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` → `OD1_RETAIN` |
| F-17 | no detection domain | 596 vs 278, 422 | `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` is evaluated at `N5` for "a later ruling", but the only declared commit universe is "strictly prior to `S0`", so the check has no inputs | R-13 domain |
| F-18 | undefined dereference target | 292, 410 | `revocation_ref`'s artifact path/schema is undeclared; if a revocation lives at the authority path it becomes a second `P1` candidate (the same collision as `S6`) | R-8: revocation records are identified structurally and are never candidates |
| F-19 | undeclared constant | 293, 459–461, 606, 656 | `P16`'s authority — "the same closed constant the specification declares for the permitted entitlement keys" — is declared **nowhere**; scan for `permitted\|allowlist\|entitlement key\|key set` returns only references | §3.9 |
| F-20 | producer-defined control (trap) | 293 | the new A′ snapshot tempts defining the permit set as the key set of the frozen `S2`, which would define the control by the producer's own render output | §3.9 rule 1 |
| F-21 | prose-only stronger/weaker relation | 371, 373–374 | §8 states generation-local reproducibility is strictly weaker than B1 **in prose**, with no predicate-level consequence | §3.10 final bullet |
| F-22 | count propagation | 145, 583, 619–621 | declared 31 codes must become 29 in this scope (30 composed with A′'s +1) and the `ANCHOR_DIGEST_NOT_RECORDED` note must be re-scoped | update together; §3.6 |
| F-23 | instrument gap (cross-lane) | 700 | `V-11` checks predicate→code only; **no** check tests code→condition **reachability**, so dead codes are structurally undetectable | add one check: "every §11.1 owner-ruling code has a reachable trigger under `P1`/`P15`/`P17`'s stated domain, or carries a written removal argument" |

---

## 5. Non-blocking comments

1. `P5`'s anti-replay record lives in producer-owned `S10`/`S11` (L100–101) and no predicate binds the recorded `policy_decision_id` to the verifier — an `I-7` exposure (unchanged from FR2 comment 2).
2. `P14` (L291) constrains three fields but not `decision` or the deleted `baseline_value`; `expires_at`'s `STANDING` clause is deleted, so `null` should be stated once, unconditionally, as "no expiry".
3. `CANONICAL_CONTRACTS.md` §5 (L118) supplies exactly `policy_decision_id + authority + decision_time + expires_at` and `decision = ALLOW|DENY|EXPIRED|REVOKED`. Deleting `scope` and `baseline_value` **does not** conflict with the shared contract; `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `supersedes`/`superseded_by`, `revocation_ref` and the `OD-1(b)` record are this specification's own Gate-0 fields.

---

## 6. POINT-IN-TIME snapshot of the successor revision (transient — do not rely on)

Recorded because the worktree was rewritten during this lane. Snapshot identity:
`{lines: 1019, sha256: 462faafc6ff5cdbe748ad9cd68f8abbd9c51b9f71fbd3572fa96bb9315b3b832, at: 2026-09-20T12:46:33Z, blob id: 3b591855b77dffd184f6f0cf8e19050bdaeacc92}`.
**This blob is absent from the object DB**; the observations below are a single unverified reading of a moving file and are **not** a review.

| Target-model item | Snapshot state | Evidence (snapshot lines) |
|---|---|---|
| `STANDING` removed from vocabularies/predicates | **satisfied** | L670–672 removal note; L105 decided ruling; `STANDING` occurs only in narrative + `V-21`'s scanner |
| Candidate identity / dedup / canonical commit | **partly satisfied** | L591–613 (rules 1–8) |
| … divergent-**introduction** (incomparable first appearances) | **open** | rule 2 (L595–597) says "earliest"; rules 3–4 cover descendant and divergent-**blob** cases only |
| Zero ⇒ `ABSENT`; >1 ⇒ `AMBIGUOUS` (not zero-or-many) | **satisfied** | L611–612, L775–776 |
| `FAIL_CLOSED_AMBIGUOUS` / terminal ambiguity | **open** — every `N1` failure continues; no code yields a terminal ambiguity | L612 "Any failure at `N1` forces the default of §9.4, not an abort"; L776 |
| Echo value when no ruling | **satisfied for the absent case** | L617, L612, L132 |
| … echo value for the **ambiguous** case | **open** — only `NO_ADMISSIBLE_RULING` is defined; a two-candidate ambiguity is not "no candidate" | L612, L617 |
| `S5` conditional; always-present = 12 | **satisfied** | L142, §3.2 |
| `N1` does not abort on absence | **satisfied** | L167 (stage table), §9.4 |
| `baseline_value` deleted | **satisfied** | L570-area field table; occurrence count 2, both narrative (L49/L? removal notes) |
| Entitlement permit constant declared | **satisfied** | `PERMITTED_ENTITLEMENT_KEYS` at L646–650 |
| Prohibited set complete vs C² | **open** — `temporary-exception.network` occurs **0** times; only the 2-key subset is declared | L651–654 vs C² §7.1 item 4 (L268), §15.3 N20 (L778), `verdict.py:80–84` |
| `decision_time` consumed | **open** — occurs once, only in the field table (consumer claim `P3`); `P3` (L316) tests `decision`, `expires_at`, `revocation_ref` only | L570 vs L316 |
| `superseded_by` consumed | **open** — occurs once, only in the field table (consumer claim `P1`, `P19`); neither predicate's text mentions it | L578 vs L314, L319 |
| Generation identity verifier-derived | **open** — `S3` owner is producer (L110) and L263 calls the generation identity producer-authored; `P7` (L320) requires only uniqueness + "fixed before `N1`" | L110, L263, L320, L849 |
| Manifest recomputability (I-10) | **open** — `P2` L315 still claims "no generation-authored field can select the weaker branch" while the identity is producer-authored | L315 vs L110/L263 |
| Post-anchor detection domain defined | **satisfied** | §9.5 now names the descendant-commit domain |
| … but "invalidates the anchor" retained | **open** — same F-16 premise error, unchanged | §9.5 |
| Verification-check count | **satisfied at this snapshot** | §3.4 declares 30 (`V-1`…`V-30`), preamble says `V-1`…`V-30`, 30 rows — the intermediate 1159-line state declared 28 against 30 rows |

**Action for the parent:** because the successor revision is not frozen, a **fresh review lane against a committed blob** is required for every row marked *open* above. This memo does not certify them.

---

## 7. `NOT_OBSERVED`

| Item | Status |
|---|---|
| Runtime behaviour of any owner-ruling resolver / verifier | `NOT_OBSERVED` — no code exists; no probe run (prohibited). No `PASS` is claimed for Gate 0, Stage B, this spec, or any generation. |
| The signed bundle's actual entitlement key set | `NOT_OBSERVED` — I did not run `codesign`; the allowlist was derived from the renderer + C² authority, deliberately **not** from the bundle. |
| The prior lane's claim that the sealed payload's parsed key set equals the 3-key permit set | **cited, not independently observed** (architecture review §5 #6 / L357). |
| Whether the transient "revision 2" text (blob `08fdcf80`) will reappear in the final revision | `NOT_OBSERVED` — the blob is absent from the object DB. |
| The final successor revision of the spec | `NOT_OBSERVED` — the worktree changed twice during this lane and is unstaged. |
| Whether a lane-local `AUTHORITY_PATH_DIR` exists in the repository | `NOT_OBSERVED` (the directory is not created at this base). |
| Effective model/reasoning of *this* session as opposed to the configured default | Config-level only: `agent-default-model` = `deepseek-flash` / `high` (`deepseek-official`) at `/Users/yusuf/.dsh/settings.yaml`. No runtime metadata surface was readable to confirm the session's effective values independently. |

## 8. Attestation

- I verified `git rev-parse HEAD` = `edfbd67dac384d417c460a1dc53fd714dc9c9b5f`, branch `controller/gate0/portfolio-v1`, and `main` = `origin/main` = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, before substantive work.
- All revision-1 citations were re-verified line-by-line against blob `33278b3b` via `git cat-file -p … | sed -n`. All repository claims were verified with `grep`/`sed`/`shasum`/`git hash-object`.
- I wrote **exactly one file**: this memo. I did not edit the spec, any audit, contract, plan, code, test, schema, script, `COORDINATOR_STATE.md`, or `main`; I ran no `git add/commit/push/reset/clean/checkout`; no build, sign, codesign mutation, `swift build`, live probe, network/provider call, model download, or dependency install; no nested delegation.
- I transcribed **no** personal value: no certificate common name, email address, personal name, team identifier, or home-directory literal (including the renderer's L6 literal, which is referred to but not quoted).
- I claim **no** runtime `PASS`, and I claim no certification of the successor revision.
- I did not accept the coordinator's prior "all fixed" claims; every revision-1 finding was re-derived from the frozen bytes.

`LANE_B_COMPLETE`
