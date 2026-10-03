# R2 — authority / owner-ruling / B1 review

Lane: `R2` · run `run-20260920-gate0-recovery-evidence-dag-spec` · REVIEW_ONLY (no owner decision taken).
Scope: AUTHORITY / OWNER-RULING / B1 only. All findings derived from the frozen spec bytes and repository bytes.

## 0. Preflight

| Item | Value |
|---|---|
| Repo root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Branch | `controller/gate0/portfolio-v1` (not switched) |
| HEAD SHA | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` |
| `git status --porcelain` | `?? .agents/` · `?? .stage-b-build/` · `?? docs/gate0/runs/` · `?? docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` · `?? macos/stage_b/.build/` |
| Subject | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (**untracked**; working-tree bytes) |
| `git hash-object` | `1ac1cf5e3f6562c025f35d71713389154d96678d` |
| `shasum -a 256` | `58aedf2ba93af096d485c9f72592692d3a1756e13d015e618f462b4d4edda38a` |
| Line count | `663` |

Read-only compliance: no build, `codesign`, provider, network, model, install, or live probe. No writes except this memo; `git add/commit/push` not run.
Cross-references read in full or in the cited region: `docs/architecture/CANONICAL_CONTRACTS.md` (168 lines, §1 `:24–41`, §5 `:115–147`); `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (`:1037–1062` OD-1, `:826–848` §5.7b/V2, `:888–906` V1/V2); `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-B-owner-authority-binding.md` (`:748–762` OPEN-B1…B7).
My own off-spec measurement for §9.5: `git config --get commit.gpgsign` → `true`; `gpg.ssh.allowedSignersFile` → unset (exit 1, `error: gpg.ssh.allowedSignersFile needs to be configured`); `git log -5 --pretty='%G?'` → `N` ×5; `git log --pretty='%an|%ae' | sort -u` → **three** identities (`Centaurioun|86323645+…`, `Gate-0 Controller|gate0@local`, `Gate-0 Controller|gate0-controller@local`; 436/33/29 commits).

## 1. B1 unavoidability

**Constructed resolution function** (from `P1` `:251`, `P2` `:252`, `P3` `:253`, `P4` `:254`, `P5` `:255`, `P8` `:258`, `P10` `:260`, §9.2–§9.4, §9.6, §11.1 `:493–500`):

```
resolve(S0, generation G):
  cand := the rule(s) named by the tuple G declares in frozen S3 (§9.3 :382, §9.6 :430)   # domain UNSPECIFIED
  for c in cand:
      absent / path or commit unresolvable        -> OWNER_RULING_ABSENT|UNRESOLVABLE      -> B1
      sha256(bytes@path,commit) != c.digest        -> OWNER_RULING_DIGEST_MISMATCH         -> B1
      commit not strict ancestor of S0             -> OWNER_RULING_NOT_PRIOR               -> B1
      scope != G and scope != STANDING             -> OWNER_RULING_SCOPE_MISMATCH         -> B1
      "decision token" not in closed vocabulary    -> fail-closed (no code for token ∉ {a,b}) -> B1
      echo(S1/S3) != token(c)                      -> OWNER_RULING_BRANCH_CONFLICT        -> B1
      already consumed and scope != STANDING       -> P5 (record, code UNDEFINED)          -> ambiguous
      expired                                      -> P2 lists it (field/rule/code UNDEFINED) -> ambiguous
      revoked                                      -> P2 lists it (field/rule/code UNDEFINED) -> ambiguous
      later ruling supersedes it                   -> OWNER_RULING_SUPERSEDED_AFTER_FREEZE -> new generation
      OD-1(b) and delta empty/incomplete           -> OWNER_RULING_SUPERSESSION_INCOMPLETE / SUPERSESSION_DELTA_INVALID -> B1
      return c
  no valid candidate -> resolved_branch := OD1_RETAIN ; B1 MANDATORY                        -> B1
```

Every *terminal* path above except three reaches B1, and the three exceptions are the defects in §3–§6 below. The default direction is therefore correct: absent, unresolvable, digest-mismatched, not-prior, scope-mismatched and branch-conflicting each force B1, and the re-assertion at `N5` (`:252`) closes the post-freeze window.

**Can any producer-authored field select the weaker branch or suppress B1?** No *value* field of the owner nodes can: `I-5` (`:234`) gives the selector in-edges only from owner nodes `S5`/`S6`, and `P3` binds the `S1`/`S3` echoes to the verifier's independent recomputation. **But the election survives at node-identity level, and `P2`'s absolute claim is therefore unsupported:** §9.3 requires the *generation* to name the ruling by a 5-tuple, and §9.6 confirms "the ruling artifact referenced from the frozen `S3`" — `S3` is owned by **producer** (`:91`). With ≥2 admissible pre-`S0` rulings the producer-authored reference elects which owner node is `S5` (`P1` then passes it; `P2` never runs). Domain is undefined and ambiguity has neither a `P2` trigger nor a §11.1 code (BLOCKER-1). Additionally `S11` (`VERIFICATION_RECORD`, owner = **producer**, `:99`) is the declared home of "the B1 result" (§3.2 `:115`) and of "branch resolution" (`:99`), and no predicate binds those recorded values to the verifier's `N5` computation (non-blocking, §10.4).
Name for §3.1's node table: **`S3` (producer) — its reference/echo tuple elects which owner ruling is authoritative; and `S11` (producer) records the branch/B1 result with no verifier-binding predicate.** No owner-node value field can select the weaker branch.

## 2. Field-set audit

Required field | present? | unambiguous? | consumed by a predicate? | notes
---|---|---|---|---
`policy_decision_id` | yes `:357` | yes | yes (`P1` via reference tuple/path) | —
`authority` | yes `:358` | **NO** | **NO** | "owner identity as recorded in the authoring commit" — `P1` never reads it; commits are unsigned (`%G?`=`N`) and three identities exist, so owner and controller are not separable
`decision_time` | yes `:359` | yes | **NO** | self-declared timestamp; no predicate, no ordering relation to `S0`
`expires_at` | yes (conditional) `:360` | **NO** | **NO** | "only if applicable"; no evaluation instant, no clock owner, no code
`scope` | yes `:361` | **NO** | partly (`P1`) | token set is `{generation_id, STANDING}` while `P1` requires it to "name this generation"; `generation_id` reads as a type, not a value (§3)
`od_1_reading` | yes `:362` | **NO** | via `P1` "decision token" only | field name never appears in `P1`; the required OD-1(b) vocabulary check is textually attached to an unnamed token (BLOCKER-2)
`baseline_policy` | yes `:363` | **NO** | **NO** | duplicates `od_1_reading`; no coherence predicate (BLOCKER-2)
`baseline_value` | yes (conditional) `:364` | yes | **NO** | `P8` hard-codes the literal `c6e5d058…`; the field is never compared
`supersession_permitted` | yes `:365` | yes | **NO** | not required to be `YES` for `OD-1(b)`; `NO` + `od_1_reading=b` passes `P1` (BLOCKER-2)
`supersedes`/`superseded_by` | yes `:366` | partly | **NO** | §9.4(2) `:399` demands `supersedes` "naming the original ruling", but `P10` only checks the delta resolves to `S6`, never to `S5`
`revocation_ref` | yes `:367` | partly | **NO** | no predicate dereferences it; no code (BLOCKER-3)
`generation_applicability` | yes `:368` | **NO** | **NO** | overlaps `scope`; two required fields, same "or `STANDING`" union, neither authoritative
`applicable_spec`/`applicable_plan` | yes `:369` | yes | **NO** | §9.4(5) `:404` "may be required" revision is unenforced
OD-1(b) record (`superseded_value`, `replacement_value`, `owner_visible_delta`, `historical_value_retained`) | yes `:370` | partly | `P10` (non-empty only) | "incomplete" undefined (OPEN-B4 left open, correctly not decided)
Closed vocabulary | partially | **NO** | partly | `decision ∈ {ALLOW,DENY,EXPIRED,REVOKED}` `:373` is declared but **the `decision` field is absent from the field table** `:355–370`; `P2`'s resolved symbol `OD1_RETAIN` `:252` is in no vocabulary and is defined nowhere (occurs once in the document)

The historical OD-1(b) record also carried `owner_authorization_ref` (design `:474`, `:836`) and a `V2 guard` (`:848`, `:900`, code `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` `:1014`). `owner_authorization_ref` has no §9.2 counterpart (§9.4(2)'s `S6.policy_decision_id` + `supersedes` may carry the same intent — ambiguous); V2 is substantively carried by `P10` + `OWNER_RULING_SUPERSESSION_INCOMPLETE`/`SUPERSESSION_DELTA_INVALID`. So §9.2+§9.4 does require the substance of the historical OD-1(b) record, except that "complete" is undefined (OPEN-B4).

## 3. Closed vocabularies

`od_1_reading ∈ {a, b}` `:372`, `baseline_policy ∈ {RETAIN_AND_APPLY, SUPERSEDED}` `:372`, `supersession_permitted ∈ {YES, NO}` `:372`, `scope ∈ {generation_id, STANDING}` `:373`, `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}` `:373`; rule: "No other token is admissible; an unknown token is a fail-closed condition, never a silent default" `:374–375`. No `OTHER`/`UNKNOWN` escape token exists in any enumeration — genuinely closed in the *declarative* sense, and the fail-closed rule is stated.

Falsified in the *operative* sense: (a) `decision` is vocabulary-declared but not field-declared (`:355–370`), so the fail-closed rule binds a token no predicate reads (BLOCKER-3); (b) `baseline_policy` and `supersession_permitted` are vocabulary-valid but read by no predicate (BLOCKER-2); (c) `scope`'s literal token set makes a concrete generation identity an "unknown token" — under `:374` that is fail-closed, so either `P1`'s "`scope` names this generation" `:251` is unsatisfiable for generation-scoped rulings, or the entry is a type union, not a token set; (d) `supersedes`/`superseded_by`/`revocation_ref` are `<RULING_ID> | none` unions with no unknown-token rule; (e) the resolved branch symbol `OD1_RETAIN` `:252` is outside every vocabulary and is never defined. Items (c)–(e) are ambiguity, not fail-open, and are non-blocking; (a)/(b) are BLOCKER-2/3.

## 4. Resolution and binding

Binding form: repository path + blob + commit + strict ancestry + `policy_decision_id` — **present and correct** (§9.3 `:379–385`; `S5` row `:93`), with the digest subject = the whole ruling file at the pinned commit-path (§9.1 `:341`). Independent verifier re-resolution: **described at the level of "what", not "how"** — §9.3 `:384`: "The verifier resolves it **independently from Git history**, never from the generation's content"; §12.2(2) `:544` makes it a Tier-1 step; but no algorithm, no named ref, no enumeration domain, no precedence rule is given. Token source: **machine-readable, correct** — canonical-JSON fenced block, never prose/headings (§9.1 `:341`, §9.6 `:423–425`).

Totality: **asserted, not achieved** — §9.6 `:426`: "Resolution must be **total**: exactly one candidate ruling, or a fail-closed stop. Ambiguity is a failure condition, not an invitation to choose." Two readings, both defective: (i) domain = the generation-declared tuple (§9.3) ⇒ uniqueness is vacuous (path+commit identify one blob) and the producer-elects defect of §1 survives; (ii) domain = all rulings on an authority ref ⇒ the ref is unnamed (`:379` "a durable authority ref"), and since generation-scoped and `STANDING` rulings both accumulate, multiple candidates are normal, giving either permanent fail-closed or an undefined precedence between a generation-scoped and a `STANDING` ruling that disagree. Neither "ambiguous" nor "multiple candidates" appears in `P2`'s trigger list `:252`, and §11.1 `:489–518` (26 rows, verified by count) contains no ambiguity code, so the mandated fail-closed stop has no vocabulary entry (BLOCKER-1).

## 5. `OD-1(a)` / `OD-1(b)`

`OD-1(a)` is faithful: §9.4 `:390–393` maps "NO VALID RULING → `OD-1(a)`-equivalent fail-closed behavior → B1 MANDATORY", and `P8` `:258` checks `sha256(S8) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` on `S8` = verifier-derived `codesign -d --entitlements :-` **stdout only** (`:96`) — which the historical design identifies as OD-1(a) with that digest (design `:1044–1048`), reproduced on the 768-byte stdout-only stream in the final-recertification lane (`RC3R` `:110–132`; I did not run `codesign`, per the method rules). Parsed-vs-byte discipline `:328` correctly separates `parsed(S8)==parsed(S2)` from byte-exact B1.

`OD-1(b)` is **under-specified in the fail-open direction**. §9.4's preamble `:395` says "**all** of the following are required, or the supersession is inadmissible and the default applies", but items 4 and 5 are not requirements: item 4 `:402` "additional value-level entitlement closure **may** be required on this path (`P9` plus the `OD-1(b)` allowlist closure of §12.2)", item 5 `:404` "a narrow C² specification revision **may** be required". §12.2(8) `:552` names only "**Relevant entitlement-key closure for the selected OD path**": the allowlist is never defined, has no predicate, and `ENTITLEMENT_ALLOWLIST_VIOLATION` is named at §12.3 `:564` but is **absent from §11.1's 26-code vocabulary**. Consequence: under `OD-1(b)` B1 is superseded and the only candidate compensating value-level control is (i) optional by its own wording and (ii) undefined — so a ruling with `od_1_reading=b` + `S6` + a non-empty delta reaches `OD-1(b)` with no entitlement-key closure at all (BLOCKER-5). Against `CANONICAL_CONTRACTS.md` §1 `:36` ("Effective permission is recomputed at use time") and §5 `:135–141` ("Any … change requires a new decision"; "Unknown, expired, or revoked policy denies dispatch"): the recomputation-at-use-time obligation is only partly honored — `P4`/`P5`/`P2` do recompute, but expiry/revocation cannot be recomputed (§6) and a `STANDING` ruling is exempted from the one-shot rule.

Nothing under `OD-1(b)` requires authority beyond the external owner ruling plus `S6`; and their provenance is unverifiable by construction (§9.5). That residual is disclosed, not hidden.

## 6. Freshness / replay / revocation / expiry

- **Post-freeze supersession — handled.** `P4` `:254` (post-`S7` owner act invalidates the anchor; only a new generation with a new anchor is lawful) + `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` `:499` at `N5`: fail-closed and anchor-invalidating. Detection *domain* for "a later ruling" is unspecified (folds into BLOCKER-1); direction is safe.
- **Supersession incompleteness — handled.** `P10` `:260` + `OWNER_RULING_SUPERSESSION_INCOMPLETE` `:500` / `SUPERSESSION_DELTA_INVALID` `:513`; empty-but-present fails closed. "Complete" is undefined (OPEN-B4) → non-emptiness is the operative test.
- **Replay / one-shot — asserted, not designed.** `P5` `:255` ("A ruling already consumed by a committed generation may not authorize a second one unless it is explicitly `STANDING`") is marked `MACHINE`, yet no consumption record, field, node, ledger or enumeration is defined anywhere (§0 grep: every "consum*" hit is a node-table/`I-10`/renderer use), no failure code exists, and "already consumed" is absent from `P2` `:252` — so replay is not even in the fail-closed trigger list (BLOCKER-4).
- **Expiry — asserted, not designed.** `P2` `:252` lists "expired"; `expires_at` `:360` is "only if applicable" with no evaluation instant and no predicate; `decision`'s `EXPIRED` token has no reading field; no §11.1 code (BLOCKER-3).
- **Revocation — asserted, not designed.** `P2` `:252` lists "revoked"; `revocation_ref` `:367` is required but dereferenced by no predicate; `decision`'s `REVOKED` token has no reading field; no §11.1 code (BLOCKER-3).

Result: two of the four (replay, expiry, revocation) are not fail-closed — they are silently ignored, which is fail-open for a lapsed or replayed owner authorization that selects the weaker branch.

## 7. Attestation claim calibration

**No cryptographic-attestation claim is made**, and the prohibition is explicit: §9.5 `:412–415` supports exactly `EXTERNAL_TO_GENERATION + INDEPENDENTLY_RE_RESOLVABLE` and states "**`TAMPER_PROOF_OWNER_SIGNATURE` is not made and must never be made** for this mechanism"; §1.3 `:50–51` disclaims requiring or claiming "cryptographic attestation of any owner act". §9.5 `:417–419` correctly disambiguates "external" as "**external to the generation** — an in-repository artifact at a commit strictly prior to `S0` — and it does **not** mean external to the repository", and correctly makes an off-repository ruling inadmissible. §9.7 `:436–439` refuses the shape⇒provenance inference, and §14.2 `:636` discloses `R12` producer-authored self-attestation.

Two calibration defects, neither a claimed attestation: (a) §9.5's own measurement `:415` says "all actors share one Git identity", but the repository has **three** distinct author identities (436/33/29 commits) — the direction is conservative (attestation is even weaker than stated), so this is a factual error in a supporting claim, not an overclaim; (b) §14.1's `MC-3` row `:625` says the authorship channel is "Closed by externalization plus binding", while §9.5 concedes a colluding writer of the authority ref defeats it — the honest wording is "closed as to generation B's own content, not as to a pre-`S0` writer". Non-blocking.

## 8. `OPEN-B*` pre-emption check

LANE-B `:755–761` (all seven are owner questions; preferences, not decisions).

| Open item | Spec text | Assessment |
|---|---|---|
| `OPEN-B1` which ref carries the ruling | §9.3 `:379` "committed to a durable authority ref, reachable from and strictly prior to `S0`'s commit" | **Not pre-empted** (ref unnamed), but the non-naming is itself the domain defect in BLOCKER-1 |
| `OPEN-B2` may a ruling be `STANDING`? | `scope ∈ {generation_id, STANDING}` `:361`/`:373`; `P5` exempts `STANDING` `:255` | **PRE-EMPTED / effectively decided** while §1.3 `:47–48` says it "remains **undecided**" (BLOCKER-6) |
| `OPEN-B3` ruling home path | §9.1 `:340` "**Path (normative constant, one home only):** `docs/gates/gate0/rulings/<RULING_ID>.md`" | **Pre-empted** (LANE-B's preferred option adopted as a normative constant); non-blocking — the choice is at the architectural-policy level with recorded reasons `:344–349`, but §1.3's blanket claim should be qualified |
| `OPEN-B4` minimum `owner_visible_delta` content | §9.2 `:370`; `P10` `:260` "empty-but-present … does not satisfy it" | **Correctly left open**; but the residual ("incomplete" undefined) is the operative limit of the `OD-1(b)` record guard |
| `OPEN-B5` authorize the codes / Tier-1 grant | §11.1 codes; §12.1 `:532–535` "authorizes nothing" | **Not pre-empted**; §12.2 shapes scope without granting it |
| `OPEN-B6` repair `A14↔A17` in the same revision | §3.2 `:109–112` drops `A17`; `I-1` `:187–193` | Not pre-empted — dissolved by the accepted architecture replacement, not silently decided |
| `OPEN-B7` `R-a` vs `R-b` (A16 split) | §3.2 `:115–117` "`A16` … **split by immutability timing**" | **Apparent pre-emption** of the `R-b` framing (though `A17` also no longer exists, so `R-a` is inapplicable); non-blocking |

`OD-1`…`OD-9` are not decided by the spec: `§9.4` defaults to `OD-1(a)`-equivalent and §10 `:265–268` resolves `OD-C1` "at the architectural policy level" only, which I read as consistent with §1.3.

## 9. BLOCKERS

1. **Producer-authored node identity can elect the weaker branch; resolution totality is undefined and ambiguity is not fail-closed.**
   Spec: §9.3 `:382` "The generation references it **only** by: `(repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id)`"; §9.6 `:430` "the ruling artifact referenced from the frozen `S3`"; `P2` `:252` "No generation-authored field can select the weaker branch"; §9.6 `:426` "Resolution must be **total**: exactly one candidate ruling, or a fail-closed stop. Ambiguity is a failure condition".
   Defect: `S3` is producer-owned (`:91`), so with ≥2 admissible pre-`S0` rulings the producer-authored reference elects which owner node is `S5` and `P1` passes it — `P2` never runs. The named "durable authority ref" is never identified, no candidate enumeration domain exists, no precedence rule exists between a generation-scoped and a `STANDING` ruling that disagree, and neither "ambiguous" nor "multiple candidates" appears in `P2` `:252` or in §11.1 (`:489–518`, 26 rows). Under the declared-tuple reading, "exactly one candidate" is vacuous; under the enumerate-all reading, `OD-1(b)` becomes unreachable and `STANDING` is the only admissible scope.
   Materiality: B1 unavoidability under the default is not what is claimed — a producer-owned field can elect the weaker branch whenever two owner rulings exist, and the mandated ambiguity stop has no failure code.
   Minimal correction: name the authority ref; define the candidate domain; require the verifier to enumerate every ruling admitting this generation and fail closed unless exactly one does; state the generation-scoped/`STANDING` precedence (or fail closed); add `OWNER_RULING_AMBIGUOUS` to §11.1 and to `P2`'s trigger list.

2. **Branch selection is encoded in three mutually unconstrained fields, and `P1`'s vocabulary check names an ambiguous token.**
   Spec: `P1` `:251` "the decision token is in the closed vocabulary (§9.2)"; §9.2 `:362–365` requires `od_1_reading` (`{a,b}`), `baseline_policy` (`{RETAIN_AND_APPLY, SUPERSEDED}`), `supersession_permitted` (`{YES, NO}`); `:373` declares `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`.
   Defect: no predicate relates the three branch fields, so a ruling encoding `od_1_reading=b` with `baseline_policy=RETAIN_AND_APPLY` (or `supersession_permitted=NO`) passes `P1` and no rule says which governs. "The decision token" is the only token `P1` validates, yet §9.2 has both `od_1_reading` ("the OD-1 branch selection") and `decision` ("the ruling's effectiveness state"): under either reading exactly one of them is unvalidated by every predicate.
   Materiality: `OD-1(b)` admissibility becomes undecidable from the machine-readable record; a contradictory ruling is neither rejected nor defaulted, so B1 applicability can be read either way.
   Minimal correction: name `od_1_reading` explicitly in `P1`; add an effectiveness check `decision = ALLOW`; add a coherence predicate (`od_1_reading=a ⇔ baseline_policy=RETAIN_AND_APPLY`; `od_1_reading=b ⇒ supersession_permitted=YES`) with a `§11.1` code and a `P2` trigger.

3. **`P2`'s "expired" and "revoked" triggers have no field, no rule, and no code.**
   Spec: `P2` `:252` "Absent, unresolvable, digest-mismatched, stale, superseded, **expired, revoked**, scope-mismatched, or branch-conflicting ruling ⇒ … **B1 mandatory**"; §9.2 `:360` "`expires_at` | validity end; absent means no expiry | only if applicable"; `:367` "`revocation_ref` | `<RULING_ID>` or commit that revokes this ruling, or `none` | yes"; `:373` "`decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`".
   Defect: the `decision` field carrying `EXPIRED`/`REVOKED` is **absent from §9.2's field table** `:355–370`; `expires_at` has no evaluation instant, clock owner, or predicate; `revocation_ref` is dereferenced by no predicate; §11.1 `:493–500` defines no expiry or revocation code.
   Materiality: contradicts `CANONICAL_CONTRACTS.md` §5 `:138` "Unknown, expired, or revoked policy denies dispatch" and §1 `:36` "Effective permission is recomputed at use time"; a lapsed or revoked owner ruling selecting the weaker branch is silently honored, i.e. `P2`'s `MACHINE` claim is false for these two triggers.
   Minimal correction: add `decision` (required) to the field table and consume it; define the expiry evaluation instant for each evaluation stage (absent `expires_at` = no expiry only when `scope=STANDING`); consume `revocation_ref` in `P1`/`P2`; add `OWNER_RULING_EXPIRED`/`OWNER_RULING_REVOKED` (or one `OWNER_RULING_NOT_EFFECTIVE`) to §11.1 and to `P2`'s list.

4. **`P5` replay protection has no consumption record, no field, and no failure code.**
   Spec: `P5` `:255` "A ruling already consumed by a committed generation may not authorize a second one unless it is explicitly `STANDING`" — kind `MACHINE`.
   Defect: nothing in the document defines where "already consumed" is recorded (no node, field, ledger, or enumeration; every "consum*" occurrence is a node-table/`I-10`/renderer use), and "already consumed" is absent from `P2` `:252` and from §11.1.
   Materiality: a generation-scoped ruling that reads `b` can be replayed to re-authorize `OD-1(b)` in a second generation with no owner act and no fail-closed trigger — stale-ruling replay, the exact hazard `P5` claims to defeat, is undetectable.
   Minimal correction: define the machine-readable consumption record (e.g. each `S13`/`S10` records the consumed `policy_decision_id`, and `P5` enumerates committed generations reachable in history), and add `OWNER_RULING_ALREADY_CONSUMED` to §11.1 and to `P2`'s trigger list.

5. **`OD-1(b)`'s compensating control is optional by its own wording and undefined.**
   Spec: §9.4 `:395` "**all** of the following are required, or the supersession is inadmissible and the default applies"; item 4 `:402` "additional value-level entitlement closure **may** be required on this path (`P9` plus the `OD-1(b)` allowlist closure of §12.2)"; item 5 `:404` "**may** be required"; §12.2(8) `:552` "**Relevant entitlement-key closure for the selected OD path.**"
   Defect: items 4–5 contradict the preamble; the allowlist closure is never defined, bound to no predicate, and has no §11.1 code (`ENTITLEMENT_ALLOWLIST_VIOLATION` appears only at §12.3 `:564`, not in the vocabulary `:489–518`).
   Materiality: under `OD-1(b)` the byte-exact baseline predicate is superseded, so entitlement-key closure is the remaining value-level anti-widening control; making it a "may" leaves a lawful `OD-1(b)` generation with no entitlement-key control, unreported by any failure code.
   Minimal correction: make the `OD-1(b)` allowlist closure normative (define the allowed key set on the verifier-derived `S8`), bind it to a predicate evaluated at `N5`, add its failure code to §11.1, and delete the "may" from item 4 (item 5 should state the C²-revision obligation or name the owner decision that waives it).

6. **`OPEN-B2` is effectively decided in the weaker direction while §1.3 claims it undecided.**
   Spec: §1.3 `:47–48` "It does **not** take any owner decision. `OD-1`…`OD-9` and Lane B's `OPEN-B1`…`OPEN-B7` remain **undecided**"; §9.2 `:361` "`scope` | `generation_id` | `STANDING` | yes (no default)"; `P5` `:255` exempts `STANDING` from one-shot consumption. LANE-B `:756` makes "May a ruling be `STANDING` … or must it be generation-scoped?" an owner question.
   Defect: the spec admits the `STANDING` class normatively (and, because `scope ∈ {generation_id, STANDING}` literalizes a type name, `STANDING` is arguably the only mechanically admissible scope — §3(c)), so the open owner question is answered by construction while §1.3 asserts the opposite; no Generation-B gate (§12.2) requires `OPEN-B2` to be decided first.
   Materiality: a `STANDING` ruling reading `b` is permanently exempt from `P5`, i.e. it re-authorizes `OD-1(b)`/B1-suppression for every later generation without a fresh owner act — an unauthorized, security-relevant decision in the fail-open direction.
   Minimal correction: either forbid `STANDING` (`scope` = generation-scoped only) until the owner decides `OPEN-B2`, or state explicitly — in the same manner as `OD-C1` `:265–268` — that the spec resolves `OPEN-B2` at the architectural-policy level, record why that is not an owner decision, and add "`OPEN-B2` decided" to the §12.2 pre-execution preconditions.

## 10. NON-BLOCKING COMMENTS

1. **`OD1_RETAIN` is undefined.** `P2` `:252` resolves to `resolved_branch := OD1_RETAIN`; the symbol occurs exactly once in the document, is in no closed vocabulary, and is only inferable via §9.4's "`OD-1(a)`-equivalent". Define it, or use `od_1_reading=a` as the resolved value.
2. **Unbound normative fields violate the spec's own `I-10` `:239` and check `V-9` `:593`.** By my count §9.2 declares at least eight fields consumed by no predicate (`authority`, `decision_time`, `expires_at`, `baseline_policy`, `baseline_value`, `supersession_permitted`, `supersedes`/`superseded_by`, `revocation_ref`, `generation_applicability`, `applicable_spec/plan`). `V-9` would fail on this text; the spec should either bind or demote them.
3. **Failure-code count mismatch (outside my lane; for the counts reviewer).** §11.1's heading `:489` says "Vocabulary (18 codes, …)" while the table has **26** rows (mechanically counted) and §3.4 `:136` declares 26. `C-1`'s "counts are stated correctly" is not true for §11.1's heading.
4. **`S11` records the branch/B1 result and has no verifier-binding predicate.** §3.1 `:99` assigns `S11` to **producer** and §3.2 `:115` places "the B1 result" in it; `P3` `:253` binds only the `S1`/`S3` echoes to the verifier's independent computation, and no predicate requires `S11`'s recorded branch/B1 values to equal the verifier's `N5` result. Recommend a predicate (or moving that field to a verifier-owned node), consistent with §9.7 `:436–439`.
5. **§9.1's "cannot diverge" is imprecise.** `:341–343` says the whole-file digest means "the rationale and the machine-checked selection cannot diverge"; a whole-file digest proves byte-immutability, not prose/JSON agreement. Harmless because §9.6 `:423` fixes the token source to the JSON block; reword.
6. **`OPEN-B7`/`OPEN-B3` framing.** §3.2 `:115` adopts the `R-b` "split by immutability timing" shape and §9.1 `:340` fixes the `OPEN-B3` path (LANE-B's own preferred option). Recommend §1.3 name these two as "resolved at the architectural-policy level, not decided as owner questions".
7. **§9.4 item 2's `supersedes` is not enforced.** `:399` requires `S6` to name the original ruling; `P10` `:260` only requires the delta to resolve to `S6`. Add the `S6.supersedes == S5.policy_decision_id` check.
8. **§15 says "≤ 900" via `V-13` `:597`** while §15 `:644` sets target 500–800; the file is 663 lines — compliant, no action.

## 11. Verdict

`R2_BLOCKED`

Six blockers. B1 is mandatory on the *default* path (absent / unresolvable / digest-mismatched / not-prior / scope-mismatched / branch-conflicting all force it, re-asserted at `N5`), and no owner-node *value* field can select the weaker branch. But `P2`'s stronger claim is falsified by producer-owned node-identity election (BLOCKER-1), branch admissibility is undecidable from contradictory unconstrained fields (BLOCKER-2), expiry/revocation and replay are asserted but not made fail-closed (BLOCKER-3, BLOCKER-4), `OD-1(b)`'s compensating control is optional and undefined (BLOCKER-5), and `OPEN-B2` is decided while §1.3 says it is open (BLOCKER-6). The attestation claim limit (§9.5) and the machine-readable token source (§9.1/§9.6) are honest and correct; one supporting measurement ("all actors share one Git identity") is factually wrong in the conservative direction.
