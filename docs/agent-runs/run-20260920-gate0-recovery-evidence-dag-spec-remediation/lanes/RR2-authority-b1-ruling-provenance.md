# RR2 — Authority / B1 / Ruling-Provenance Certification

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RR2` — fresh `REVIEW_ONLY` independent certifier
**Scope:** formal design-ruling record · provenance honesty · `CANONICAL_CONTRACTS.md` §5 relationship ·
`OD-1(a)`-only structural proof · B1 unconditionality · no producer election · runtime-policy separation ·
state reconciliation · higher-authority conflict check · architecture invariance
**Verdict:** **`RR2_BLOCKED`** — three material blockers (`MB-RR2-1`…`MB-RR2-3`)

---

## 1. Isolation preflight

The two absolute path values are replaced below by `<repo-root>` and `<user-home>` because this lane's own
hard prohibition forbids transcribing a concrete local username/home prefix into any file it writes. Every
other field is verbatim. **Stated explicitly: `repository_root` and `worktree_path` are the only two
substitutions; both are absolute local paths on this host and are deliberately not reproduced.**

```
repository_root=<repo-root>
worktree_path=<repo-root>-lanes/RR2
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RR2
base_sha=6b4ee26483ccadb399483f039d3901d00740f42a
head_sha=6b4ee26483ccadb399483f039d3901d00740f42a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RR2-authority-b1-ruling-provenance.md
```

Commands (all run with cwd = the lane worktree):

| Check | Command | Observed |
|---|---|---|
| worktree | `pwd` | the lane worktree path (absolute; not transcribed) |
| branch | `git rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RR2` |
| head | `git rev-parse HEAD` | `6b4ee26483ccadb399483f039d3901d00740f42a` |
| clean tree | `git status --porcelain` | empty |
| `head_sha == base_sha` | comparison | **TRUE — preflight PASS, no `BLOCKED` memo required** |

## 2. Effective model / reasoning — verified from this lane's own DSH session descriptor

Read from `$DSH_HOME/sessions/<project-scoped-dir>/<DSH_SESSION_ID>/session.v3.jsonl.zstd`
(`zstd -dc`), i.e. **this lane's own session**, not a spawn contract:

| Source record | Field | Value |
|---|---|---|
| `subagent/descriptor` (`data`) | `agentProvider` | `deepseek-official` |
| `subagent/descriptor` (`data`) | `agentModel` | `deepseek-flash` |
| `subagent/descriptor` (`data`) | `agentReasoningEffort` | `high` |
| `request/header` (`header.config`) | `provider` / `model` / `reasoningEffort` | `deepseek-official` / `deepseek-flash` / `high` |
| `session` | `origin` / `delegationDepth` | `subagent` / `1` |

**Both independent records agree.** Effective model/reasoning = **`deepseek-official` / `deepseek-flash` /
`high`** — matches the contract. `DSH_WEB_URL` = `http://127.0.0.1:3080`.

## 3. Subject — frozen candidate identity (independently re-derived)

| Item | Declared | Re-derived at `HEAD` | Verdict |
|---|---|---|---|
| `SPEC_PATH` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | exists | MATCH |
| `SPEC_BLOB` | `7778b5cf57653e9eee1ec102031096c5d9446400` | `git rev-parse HEAD:<path>` → same | MATCH |
| `SPEC_SHA256` | `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179` | `git show HEAD:<path> \| shasum -a 256` → same | MATCH |
| `SPEC_LINES` | `1251` | `wc -l` → `1251` | MATCH |
| `DESIGN_RULING_PATH` | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` | exists (sole file in `docs/gates/gate0/rulings/`) | MATCH |
| `DESIGN_RULING_BLOB` | `8259d48aac1bac40878a5288fc70e95f353431ac` | `git rev-parse HEAD:<path>` → same | MATCH |
| `COORDINATOR_STATE_BLOB` | `d970489b68a9c28b4e44cb2ab989237ab3adb5d6` | `git rev-parse HEAD:docs/gates/gate0/COORDINATOR_STATE.md` → same | MATCH |

Governing authorities for the conflict check, resolved **by blob hash**, not by name:

| Declared identity | Resolved path at `HEAD` | Verdict |
|---|---|---|
| C² rev-6 spec `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | MATCH |
| revision-9 plan `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | MATCH |
| `CANONICAL_CONTRACTS.md` | blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | as §1 of the spec declares |

Read in full for this lane: the frozen spec (1251 lines), the design ruling record (256), `COORDINATOR_STATE.md`
(271), `CANONICAL_CONTRACTS.md` (168, esp. §5), `STATE_MAINTENANCE_PROTOCOL.md` (153), the remediation run
ledger (416), the revision-2 closeout (targeted), the remediation closeout (120), and the C² rev-6 / rev-9
plan surfaces (targeted token sweep for the conflict check).

---

## 4. Scope findings

### 4.1 Item 1 — formal design ruling record · `POSITIVE_CONFIRMATION`

Exists at the declared path at the frozen commit with the declared blob (§3). Every required attribute is
present:

| Required attribute | Evidence (record line) |
|---|---|
| unique decision-record id | `:14` `decision_record_id = GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`; also in the canonical JSON block `:37` |
| authority | `:18` direct owner delegation to the Gate-0 coordinator for routine repository-local **design** decisions |
| decision time | `:17` `decision_time = 2026-09-20` (no finer instant claimed) |
| exact scope | `:16` `decision_scope`; `§3` `:114–118` in-scope list; `§1` `:15` `record_class = DESIGN_AUTHORITY_RECORD` |
| validity | `§3` `:122–125` valid from `decision_time` until superseded/revoked; repository-resolvable, not signature-resolvable |
| supersession / revocation semantics | `§6` `:208–215` forward-only supersession with four named conditions; explicit revocation; `supersedes`/`superseded_by`/`revocation_ref` = `none` (`:21–23`); `expires_at = null` (`:24`) |
| explicit exclusions | `§5` `:182–202` ten enumerated exclusions, with "Exclusions are part of the decision" |
| avoids carrying its own commit SHA/blob/digest | **VERIFIED**: `grep -nE '\b[0-9a-f]{7,39}\b'` → NONE; `{40}` → NONE; `{64}` → NONE. `:28–30` states the omission and why; `§8` `:250–255` records path + `self_reference = NONE` |

**Design authority vs future runtime policy decision — distinguished, not blurred.** `§2.2` `:72–79`
states the record is **not** the future Generation-B runtime policy decision, that under §5 such an artifact
is runtime-scoped with a different field set, that no such artifact is created, and that none of the §4
decisions may be consumed as one. `§5` item 8 `:193–194` excludes it. **Refusal to pretend the design record
authorizes runtime execution:** `§2.5` `:102–104` ("No field of this record may be read at generation
runtime…"); `§2.3` `:84–86` ("no field of this record may be read as a runtime `decision = ALLOW`"); §7
`:239–242` "May not conclude: … that implementation, execution, probing, egress or promotion is authorized".

### 4.2 Item 2 — provenance honesty · `POSITIVE_CONFIRMATION`

`§4.1` `:149–170` declares a provenance class per recorded item, covering **all nine** decision items
(`DR-1`…`DR-9`):

- `DR-1`…`DR-5` → `FIRST_TIME_DECISION_HERE` + **republication of an undecided token** (they were recorded
  *undecided* on the recovery-design surface — `:156–160`, and `:172–176` states the state-surface status
  honestly, including that this record does not edit that surface);
- `DR-6`, `DR-7` → `FIRST_TIME_DECISION_HERE`, adopted from **previously recorded proposals** (`:161–162`);
- `DR-8` → **`REPUBLICATION` of an existing terminal record**, deciding nothing new (`:163`);
- `DR-9` → `FIRST_TIME_DECISION_HERE`, no prior tracked home (`:164`).

`Token homonymy, explicitly resolved` (`:166–170`): the record decides the **evidence-DAG** reading only,
cites it under the non-homonymous token `OD-1(a)`, and refuses to merge it with the reproducibility-recovery
reading.

Claim limited as required: `:19` `authority_evidence_class = DURABLY_RECORDED_DESIGN_DECISION +
REPOSITORY_RESOLVABLE — the supported, and only supported, provenance claim`; `:20` `not_claimed` =
**`CRYPTOGRAPHIC_OWNER_ATTESTATION` is not claimed and must never be claimed**, with the three measured
reasons. Machine-readable confirmation: canonical JSON `:39–40`
(`authority_evidence_class` and `"cryptographic_owner_attestation_claimed": false`). Mirrored in the governed
spec `§2.3` `:136–139` and `§10.3` `:775–779`.

### 4.3 Item 3 — `CANONICAL_CONTRACTS.md` §5 relationship · `POSITIVE_CONFIRMATION`

§5's field list (`CANONICAL_CONTRACTS.md:117–125`) is: `policy_decision_id` + `authority` +
`decision_time` + `expires_at`; `source_revision_ids`/occurrence contexts; sensitivity/consent + purpose;
allowed artifact types + processing boundary/provider family/model; approval reference +
retention/deletion rule; egress manifest digest + request/spend/byte limits;
`decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`.

Every one is **declared, with a reason** — never silently omitted:

| §5 field | Ruling disposition |
|---|---|
| `source_revision_ids` / occurrence contexts | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` `:94` |
| sensitivity/consent state, purpose | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` `:95` |
| allowed artifact types, processing boundary, provider family/model | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` `:96` |
| approval reference | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` `:97` |
| `retention_rule` | **`APPLICABLE_AND_DECLARED`** (DR-5 / `OD-9`) `:98` |
| egress manifest digest, request/spend/byte limits | `NOT_APPLICABLE_TO_A_DESIGN_RECORD` `:99` |
| `decision ∈ {…}` | **`NOT_A_RUNTIME_DECISION`** `:100` |
| `policy_decision_id`, `authority`, `decision_time`, `expires_at` | addressed by `§2.3` `:81–86`: the field *form* is borrowed for **provenance/lifecycle discipline only**, `policy_decision_id` is present as `decision_record_id`, and the record **"does not claim to instantiate §5's `policy_decision` schema"** |

Because §2.3 explicitly disclaims §5 `policy_decision` schema conformance, no §5 conformance is claimed, so
the record-honesty defect described in the scope item (omitting fields while claiming conformance) is
**absent**. `§2.4`'s own framing — *"omitting these fields silently while claiming §5 conformance would be
exactly the record-honesty defect this line is remediating"* — is the correct doctrine and is honoured.

### 4.4 Item 4 — `OD-1(a)`-only scope, proved structurally · `POSITIVE_CONFIRMATION`

**Structural proof (schema/domain, predicate, branch — the three instruments §12.4 `:908–918` declares;
no literal-grep instrument is relied upon):**

1. **Nodes.** `§3.1` `:158–171` has exactly **12** `S`-rows (`S0`–`S4`, `S7`–`S13`). `S5`/`S6` have **no
   row**; `§3.2` `:183` states they are not defined. Mechanically counted: 12.
2. **Edges.** `§4.4` `:279–308` is the **sole graph of record** with **28** rows; every row satisfies
   `CONSUMER_RANK > CONSUMED_RANK`; `§4.5` declares **3** non-edges = the complete equal-rank pair set for
   ranks `0`…`9` (`S0` alone at 0; ranks 2–9 singletons).
3. **Invariant.** `§6` `I-6` `:414–415`: "**no branch selector** (this revision has no producer- or
   owner-selectable security branch and no supersession machinery; B1 is unconditional)".
4. **Predicates.** All **29** `§5.2` rows inspected: none reads a `scope` value, a `STANDING` token, a branch
   token, or a ruling/delta object. No predicate row declares a `scope` field.
5. **Failure vocabulary.** All **29** `§13.1` codes enumerated (`:978–1006`): **no** `OWNER_RULING_*` code and
   **no** `SUPERSESSION_DELTA_INVALID`. The ten `OD-1(b)`-only codes plus `OWNER_RULING_NOT_PRIOR` /
   `OWNER_RULING_SCOPE_MISMATCH` appear only inside the "Removed in this revision" prose `:1008–1019`.
6. **Authority fields.** `§7.2` `:440–446`, `§7.3` `:455–460`, `§7.4` `:464–468`, `§9.7`, `§12` declare no
   `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope` or
   `STANDING` field. `§8.2` `:495–500` enumerates `identity.json`'s fields — none is one of those.
7. **No resolver / selector / delta artifact** exists anywhere: the only occurrences of `resolver` outside
   the C² filename are the removals (`:41`, `:112`, `:917`, `:1013`, `:1196`) and the unrelated §9.4
   *reference*-resolution arms (`:1068`).

**Complete occurrence inventory of the removed vocabulary** (commands: `grep -nF` per token for
`OD-1(b)`, `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`,
`STANDING`, `supersession`, `owner-ruling`, `owner delta`, `resolver`, `branch selector`, `owner_ruling`,
`S5`, `S6`, `ruling artifact`, `delta artifact`, `OWNER_RULING`, `SUPERSESSION_DELTA`). Every surviving
occurrence is classified:

| Class | Occurrences | Verdict |
|---|---|---|
| **(a) negative declaration of the removal** | `§1.1` row 1 `:41`; `§2.2` items 1–4 `:108–121`; `§3.1` `:154–155`; `§3.2` `:183`; `§4.3` `:265–270`; `§4.4` preamble `:277`; `§13.1` `:1008–1019`; `§16` `RC-C` `:1186`; `§16.1` `MC-3` `:1196`; `§17` `:1236–1238` | permitted |
| **(b) obligation / statement of a verification check** | `§12.4` three-part structural proof `:908–922`; `V-18` method+expected `:1158`; `§2.2` item 3 `:114–115` (the enumeration `V-18` verifies); the `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` reconsideration trigger `:123–125`; `§10.4` `:789` ("never a branch selector") | permitted |
| **(c) genuine live use** | **NONE** | — |

**No category (c) occurrence exists, so no blocker arises under this scope item.** The removed vocabulary
survives only as documented history and as the subject of verification obligations. `§13.2` `:1025–1030`
also correctly refuses a false single-stage invariant, and `§12.4` `:920–922` deletes the revision-2
literal-grep instrument rather than reproducing it.

### 4.5 Item 5 — B1 unconditional · `POSITIVE_CONFIRMATION`

- `P7` `:368`: *"**B1 byte-exact.** `sha256(S8_VERIFIER_EXTRACTION_BYTES)` equals the normative constant of
  §10.3. **Unconditional in this revision**: no field, echo, artifact or environment can parameterize,
  disable or weaken it."*
- `§10.2` `:762–767`: the constant is **normative authority**; *"no artifact field supplies, overrides or
  parameterizes the expected value, and no producer action can disable it"*; B1 is evaluated on the
  **verifier-derived** extraction, never a producer declaration; generation-local reproducibility is
  *"necessary but strictly weaker"* and has **no substitution relation**.
- `§7.4` `:462–468`: measured by construction — the only producer-authored `S3` values are `argv`, the
  declared output root + provenance token, and `execution_mode`; none selects a security policy; *"there is
  no branch to elect"*.
- `I-6` `:414–415` states B1 unconditional as an invariant; `§10.5` `:799–800` names *"B1 may be
  parameterized by a generation-scoped ruling"* among sentences that **must never be written**.
- **Constant consistency verified:** the B1 constant
  `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` appears exactly twice (`:559` as the
  measured `sha256` of the retained `S8`; `:763` as the normative constant) and is **byte-identical** in both.
  No other 64-hex value in the document is offered as a B1 constant.

**No artifact field, echo, environment value or producer action can parameterize, disable or weaken B1.**

### 4.6 Item 6 — no producer election · `POSITIVE_CONFIRMATION` (one mis-citation recorded separately)

- **The rule** `§7.1` `:428–434`: authority values come only from repository authority; the verifier reads
  them at the evaluation point; `S3` may **ECHO** and may **never DEFINE**; any mismatch **fails closed**;
  *"A producer cannot select a different policy by changing a generation id, a spec blob, a plan blob, a
  ruling reference, or a branch token — because there is no branch token."*
- **The tuple** `§7.2` `:440–446`: `base_controller_commit`, `applicable_spec_blob`, `applicable_plan_blob`,
  `design_record_blob` (each sourced by `git rev-parse <base_controller_commit>:<path>`), `generation_ordinal`
  (derived from committed result manifests). The design record's reference form
  `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)` is declared
  `:448–451`.
- **The echo set** `§7.3` `:455–460`: `S3` echoes exactly seven verifier-derived values plus its own
  producer-authored `argv`, declared output root + token, and `execution_mode`.
- **The enforcing predicates and code:** **`P1`** (`§5.2` `:360`) — verifier-derived authority binding and
  echo coherence, derived *before* `N1`, re-asserted at `N5`, failure code **`AUTHORITY_ECHO_MISMATCH`**;
  **`P2`** (`:361`) — verifier-derived generation identity with `generation_identity = H(base_controller_commit
  ‖ applicable_spec_blob ‖ applicable_plan_blob ‖ generation_ordinal)`, failure code
  **`GENERATION_IDENTITY_COLLISION`** on mismatch or reuse. Both are `MACHINE_REQUIRES_TIER1` with §14.2
  rows 1 and 3.
- **Channel removal at the build boundary** `§8.1` `:476–483`: the destination is verifier-constructed with
  `O_EXCL`; *"**never** supplied by a caller `--app`-style argument and **never** derived from a
  producer-authored `S3` value; that selection channel is **removed**"*; `P6` `:367` binds the measurement
  subject to commit `B` alone.
- **The only producer-authored security-adjacent value** is `execution_mode`; `§7.4` `:466–467` binds it to
  the governing C² rev-6 / rev-9 envelope checks (a **closed vocabulary** per C² rev-6's frozen Mode A),
  not to a branch selector in this design, and `P24` fails closed with `ENVELOPE_REFERENCE_NOT_ACCEPTED`.
  This is an envelope value validated by higher authority, **not** an election channel.

**No security-relevant value is producer-authored.** (The instrument that enforces the
producer-authored-`execution_mode` binding is mis-cited — see `MB-RR2-2`; the binding itself is sound.)

### 4.7 Item 7 — runtime policy decision still separate and future · `POSITIVE_CONFIRMATION`

`§10.1` `:750–758`: under `CANONICAL_CONTRACTS.md` §5 a policy decision is runtime-scoped (id, authority,
decision time, expiry, named source revisions and occurrence contexts, sensitivity/consent, purpose, allowed
artifact types, processing boundary, approval reference, retention rule, egress manifest digest and limits,
`decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`); **"This specification does not create, imply, or pre-empt that
artifact. It remains a separate pre-execution obligation of the future Generation-B turn, and no field in
this design may be consumed as one."** Reinforced at `§1.2` `:67–69` ("Nothing in this specification may be
read as a runtime policy decision"), and in the design record `§2.2` `:76–79` and `§5` item 8 `:193–194`.
**Nothing in the design is one.** Confirmed.

### 4.8 Item 8 — state reconciliation · `POSITIVE_CONFIRMATION`

Verified against `COORDINATOR_STATE.md` at the frozen commit (blob `d970489b…`):

| Required property | Evidence |
|---|---|
| distinguishes design decisions from runtime authorization | `:194–199` — every design decision "selects **design text only**"; design authority and runtime authorization "are distinct and are not transitive in either direction" |
| current governed specification revision is `NOT_READY` | `:200` — "**The current governed specification revision is `NOT_READY`.**"; revision 2 failed with thirteen material blockers and closed at `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY`; revision 3 is an uncertified draft against which "no plan may be written" |
| A′ remains selected | `:215–222`, with recorded authority and the statement that `ARCHITECTURE_RECONSIDERATION_REQUIRED` does not apply |
| implementation remains `NOT_AUTHORIZED` | `:223` — `IMPLEMENTATION_AUTHORIZED = NO` for the evidence-DAG line |
| live v3 probe remains `NOT_EXECUTED` | `:249` — `LIVE_V3_PROBE = NOT_EXECUTED` |
| Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED`, `NOT_PROMOTED` | `:250–251` |
| refuses to merge the two homonymous `OD-1` surfaces | `:237–248` — "(i) the evidence-DAG line" vs "(ii) the reproducibility-recovery design"; "they are **not the same decision record**"; the undecided-rulings clause "speaks **only** to the reproducibility-recovery design" |

**Forward-only / history-preserving — independently reproduced (not trusted from the surface's own claim):**

| Claim | Re-derived | Verdict |
|---|---|---|
| base | `git log --oneline -- docs/gates/gate0/COORDINATOR_STATE.md` → the surface was last changed by the freeze commit `6b4ee26`; parent = `d6a3b10` | confirmed |
| 0 pre-existing non-empty lines lost | base `d6a3b10` non-empty = **181**; `comm -23` of sorted base-vs-HEAD non-empty sets → **0** lines | **confirmed** |
| insertions only | `git diff --numstat d6a3b10 HEAD -- <path>` → `86  0` | **confirmed** |
| no deletions | `git diff … \| grep -c '^-[^-]'` → **0** | **confirmed** |
| no full 64-hex digest inlined | `grep -nEo '[0-9a-f]{64}'` → no match (exit 1) | **confirmed** |
| post-edit non-empty count | HEAD non-empty = **266** (271 total) | consistent |

(The surface's own entry claims "181 pre-existing → 264 post"; the frozen bytes measure **266** non-empty /
271 total. The surface's cardinality sentence is a self-description of the lane's own intermediate commit,
not of the frozen blob; it is superseded by the parent's integration correction recorded in ledger §10.1.
Recorded as an observation only — the independently verified properties above are the ones that matter.)

### 4.9 Item 9 — conflict check against higher authority · `POSITIVE_CONFIRMATION` — conflict ABSENT

Commands: `git show HEAD:<C² rev-6> | grep -nEi 'OD-?1|od_1|owner.ruling'`;
`git show HEAD:<rev-9 plan> | grep -nEi 'OD-?1|od_1|owner.ruling'`; `grep -nEi 'OD-?1|od_1|ruling' CANONICAL_CONTRACTS.md`.

| Authority | `OD-1` / `od_1` occurrences | Result |
|---|---|---|
| C² rev-6 (`f0d070f6…`) | **0** | no requirement for an `OD-1(b)` branch |
| revision-9 plan (`f6b89017…`) | **0** (`owner.ruling` also 0) | no requirement |
| `CANONICAL_CONTRACTS.md` (`c0b665d7…`) | **0** (`ruling` also 0) | no requirement |

The C² rev-6 hits returned by the sweep are its own **unrelated** frozen owner rulings (e.g. `backend_id`,
`additionalProperties`, the artifact registry, three-way tagging — C² `:158`, `:709`, `:719`, `:723`, `§22`)
and the word "reproducible" about historical version-local results (`:1701`, `:1761`). None concerns `OD-1`.

**No frozen higher authority explicitly requires the current specification to support `OD-1(b)`. The
conflict is absent**, and the spec's own `§2.2` `:127–132` "No conflict with higher authority — `MEASURED`"
statement is therefore **confirmed**. The design record's conflict rule (`§6.5` `:226–228`) is correctly
stated and is not triggered.

### 4.10 Item 10 — no new architecture · **NO** — nothing alters A′

Reasoning: (i) the A′ selection is unchanged and still asserted (`spec §1.2` `:62–65`, state `:215–222`,
ruling `DR-5` `:137`); (ii) `DR-5`/`OD-9` restricts tracked retention to the governed privacy-reduced
projection, which **is** A′'s definition, not an alteration of it; (iii) the two reviewer proposals that
*would* have altered A′ — eliding the `CodeDirectory`, and freezing the payload→`S8` transform — are the only
items recorded `REJECTED` for architecture reasons (ledger `:184–185`); (iv) every finding in this memo is a
spec-internal cross-reference/closure/record-honesty defect that leaves the node set, the graph, the seal
model, the measurement subject and B1 untouched. **Answer: NO.**

---

## 5. Material blockers

### `MB-RR2-1` — `P22` is defined but named by no `§14.2` row; the gate-coverage closure claim is false · **MATERIAL_BLOCKER**

**Re-derivation (mechanical, reproducible):** parse the prerequisite cell of every `§14.2` row
(`:1052–1073`) and compare with the predicate set of `§5.2` (`:358–388`).

```
defined predicates (29): P1 P2 P3a P3b P4 P5a P5b P6 P7 P8 P9 P10 P11 P12 P13 P14 P15
                         P16 P17 P18a P18b P18c P19 P20 P21 P22 P23 P24 P25
named by >=1 §14.2 row (28): all of the above EXCEPT P22
ORPHAN: ['P22']
```

`§14.2` rows name `P1, P3a, P3b, P2, P4, P5a, P5b, P6, P7, P8, P9, P10, P11, P12, P13, P14, P15, P16,
P17, P18a, P18b, P18c, P19, P20, P21, P24, P25, P23` (rows 1–19; row 20 `S9` later-re-measurement names no
predicate). `P22` is named nowhere: `grep -nE 'P22'` over the whole document returns only `:385` (its own
definition) and `:1075` (prose **after** the table). The §14.2 table has exactly **20** rows.

**Consequences — each is a false normative statement or a self-contradiction:**

1. `§14.2` `:1049–1050` asserts *"Every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by at least one
   row, and the check that no predicate is unguarded is `V-10`"* — **false by the spec's own table.**
2. `P23` `:386` — *"Gate-coverage closure. Every `MACHINE_REQUIRES_TIER1` predicate of this table is named by
   at least one §14.2 row"*, failure code `GATE_COVERAGE_INCOMPLETE` — its **condition is TRUE**. The
   specification therefore fails its own gate-completeness closure and, by its own rule, `GENERATION B MUST
   NOT EXECUTE`.
3. `V-10` `:1150` is a `DOCUMENT_CHECK` whose expected result is *"zero unguarded"* — running the declared
   instrument against the frozen text yields **one unguarded predicate**. `§15`'s own closing claim `:1170`
   that "a stale literal can no longer falsify a verification row" does not hold here.
4. `:1075` credits *"`P22`'s gate-coverage clause"* with making the table complete — but `§5.2` assigns the
   gate-coverage clause to **`P23`** and defines `P22` as *"Tier-1 gate. Every §14.2 prerequisite exists and
   verifies"*. Direct self-contradiction.

**Root cause (established against revision 2, not inferred):** revision 2 had a single predicate
`P26` = *"Tier-1 gate. Every §13.2 prerequisite exists and verifies, **and** every `MACHINE_REQUIRES_TIER1`
predicate is named by at least one §13.2 row"*, named by revision-2 row 23, with revision-2 prose reading
"`P26`'s gate-coverage clause" (`01d4794:…:340`, `:910`, `:912`). Revision 3 **split** that predicate into
`P22` (the gate) + `P23` (the coverage clause), gave a row only to `P23`, and updated the prose id from
`P26` to `P22` instead of `P23`. The split therefore **introduced** the unguarded predicate; it is a revision-3
regression, not an inherited defect.

**Minimum correction (not performed — `REVIEW_ONLY`):** add a `§14.2` row naming `P22`, or restore the
single-predicate form, and correct `:1075` to `P23`.

### `MB-RR2-2` — normative text names the wrong enforcing predicate / checking instrument in three places · **MATERIAL_BLOCKER**

Each is a false statement in normative text about *what enforces or checks what* — the assertion-level
record-honesty class this run's own doctrine treats as material (`MB-2`, `MB-3`, `P-MB-18`).

1. **`§12.3` `:851` — wrong predicate.** The raw-host-discovery / personal-field prohibition, including the
   tracked run ledger, is stated at `:845–850` and then attributed: *"`P24` enforces this over the
   generation's tracked artifacts."* `§5.2` `:387` defines **`P24`** as *"Envelope-reference acceptance"*
   (failure code `ENVELOPE_REFERENCE_NOT_ACCEPTED`); the raw-discovery prohibition is **`P25`** `:388`
   (`RAW_DISCOVERY_RETAINED`), named by `§14.2` row 18. The run ledger's own `P-MB-15` row (`:258`) says the
   prohibition "now has a code (`RAW_DISCOVERY_RETAINED`) and a predicate (`P25`)" — so the ledger and the
   specification **contradict each other** on the identity of the enforcing predicate. A reader implementing
   `§12.3` would find no enforcement at `P24`.
2. **`§3.3` `:205` — wrong check id for the edge-count echo.** The derived-echo table assigns the
   *Dependency edges = 28* count to `` `V-5` ``. `V-5` `:1145` scans only for self/future/duplicate edges and
   **does not count rows**; the row-count instrument is **`V-4`** `:1144` ("require the row count to equal
   §3.3's declared edge echo") — and `§15`'s honest-limits paragraph `:1170` itself lists `V-4`, not `V-5`,
   among the count-bearing rows.
3. **`§3.3` `:209` — the indexed-invariant echo has no working check.** *Indexed invariants = 12* is assigned
   to `` `V-12` ``, whose declared method (`:1152`) is reachability/consumer closure over `§13.1`, the schema
   tables of `§7.2/§7.3/§7.4/§9.7/§12.4`, and `§3.1` node consumers — it **performs no invariant count**.
   No `V-1`…`V-21` row counts `§6`'s `I-1`…`I-12`. The echo is therefore **unchecked by any declared
   instrument** — the same defect class as `MB-2`/`MB-3`, and it falsifies the closeout's claim that *"Every
   count-bearing check re-counts the table it names"*.
   Supporting (weakest of the three): `§3.3` `:193` states that *"each declared value is independently
   re-derived and checked by the self-consistency row `V-11`"*, while `V-11` `:1151` covers the failure-code
   count only.

**Not blockers under this item, for completeness:** the thirteen declared counts themselves are **all
correct** (verified: nodes 12, conditional nodes 0, stages 9, sub-stages 5, rank groups 10, edges 28,
non-edges 3, predicates 29, codes 29, invariants 12, checks 21, gate rows 20, tables 6), the
predicate→code and code→predicate mappings are 1:1 with zero duplicates and zero orphans (29/29 both ways,
re-derived), and `§3.3`'s other ten checker citations are correct.

**Minimum correction:** change `§12.3`'s `P24`→`P25`; `§3.3`'s edge-count checker `V-5`→`V-4`; and either
assign the invariant-count echo to a real counting row or remove the echo.

### `MB-RR2-3` — the run ledger's static-check evidence records two false measurements · **MATERIAL_BLOCKER**

Ledger §11 is the deterministic static-check battery the certification is asked to rely on. Two of its rows
do not reproduce against the frozen bytes:

| Ledger §11 row | Ledger observed / expected | Independently re-measured | Verdict |
|---|---|---|---|
| `:329` `tier-1 gate rows` | `21` / `21` → `PASS` | `§14.2` has **20** rows; `§3.3` `:211` declares **20**; `§17` `:1229` says "the 20-row `N8` gate (§14.2)" | **FALSE** (ledger value is the `V`-row count, `21`) |
| `:338` `predicates named by ≥1 gate row` | `29/29` / `29` → `PASS` | **28/29**; `P22` is named by no `§14.2` row | **FALSE** |

Both are contradicted by the spec text the ledger describes. `:338` is the direct false record of
`MB-RR2-1` — the battery reports the closure property as satisfied when it is not. Because these are the
verification claims on which acceptance would rest, they are material as false statements, independently of
the underlying specification defect.

**Minimum correction:** correct the ledger's `§11` rows to the measured values and record the `P22` gap
rather than asserting `29/29 PASS`. (Overlap with the record-honesty lane `RR4` is acknowledged; reported
here because the ledger is in this lane's required read set and the row is the false evidence for blocker
`MB-RR2-1`.)

---

## 6. Non-blocking observations

| ID | Class | Observation |
|---|---|---|
| `NB-RR2-1` | `NON_BLOCKING` | **Base conflation in `§14.3`.** The paragraph is headed "`MEASURED` at this base, read-only" and ends *"The design-ruling authority path of §7.2 now **exists** at this base and is introduced by this revision's turn"*. The document's own declared `Spec-writing base SHA` (`:10`) is `d6a3b10…`, where the rulings directory **did not exist** (ledger `§3.1` `:66`: "at the frozen base the directory did not exist, and this turn creates it"). The sentence is true of the *frozen candidate* (`6b4ee26`) and false of the declared *writing* base. The claim is true of the artefact under certification, so it is not material; the antecedent of "this base" should be disambiguated. |
| `NB-RR2-2` | `NON_BLOCKING` | **`V-18`'s expected cell is not literally satisfiable.** `V-18` `:1158` expects *"zero occurrences outside §2.2's historical reference and §12.4's structural proof"* for the tokens `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, `STANDING`. The bare token `scope` (e.g. `:16`, `:949`, `:1221`) and `STANDING` (`:103`, `:468`) do occur elsewhere in prose. The **method** cell is correctly field-scoped ("no field of §7.2/§7.3/§7.4/§12 or of any declared schema carries…") and is deterministically runnable with zero hits, and `§12.4` `:920` correctly declares occurrence-in-prose irrelevant. The instrument is sound; only the expected-cell phrasing invites a literal reading. Contrast `MB-RR2-1`, which is a real closure gap, not a phrasing issue. |
| `NB-RR2-3` | `NON_BLOCKING` | **Design record's `introducing_commit` is an open forward pointer at the frozen candidate.** The record `§8` `:251` and the spec `§1` `:34` both say the introducing commit is recorded forward only by the turn's run ledger and closeout; the ledger `:65` defers it to the closeout; the closeout is `PENDING_CERTIFICATION` and does not yet carry it. This is the *correct* pattern for a record that must not contain its own commit identity, and the record is fully resolvable by path + blob, so `REPOSITORY_RESOLVABLE` holds. Recorded as `NOT_OBSERVED`, not as a defect. |

---

## 7. `NOT_OBSERVED` register

No runtime `PASS` is claimed anywhere in this memo. The following are `NOT_OBSERVED` (an availability/status
condition, **not** an evidence class):

- Every `MACHINE_REQUIRES_TIER1` predicate of `§5.2` (all 29) — no implementation exists; none is enforced.
  `§5.1` `:347` correctly states that `MACHINE_AVAILABLE_NOW` *"has no members"* among `§5.2`'s predicates.
- `V-16` (`S7`/`S9`/`S13` topology and self-identity) — requires the §14.2 capabilities; not executed.
- The `§14.2` Tier-1 gate as a whole: `P22`/`GENERATION_B_TIER1_GATE_UNMET`; `§14.2` rows 1–14 and 17–20 are
  each marked "NO" for "Exists today", rows 15–16 "PARTIAL". Generation B remains ineligible.
- Live v3 Stage-B probe: `NOT_EXECUTED` (state `:249`); `C12 = NOT_OBSERVED`; Stage B `NEEDS_WORK`;
  no `CERTIFIED_CANDIDATE_SHA`; `NOT_PROMOTED`.
- Real App-Sandbox lifecycle feasibility, and any independent certification of the *design remediation* line
  beyond this memo, are `NOT_OBSERVED`.
- The empirical claims in `§8.3`/`§8.4`/`§8.5` (byte counts, offsets, the 768-byte `S8` slice, the
  `CodeDirectory` digest) are **accepted as `MEASURED`-by-the-author** but were **not re-measured by this
  lane** — they concern the preserved local fixture, which is outside this lane's read-only re-derivation
  scope and would require execution. Recorded `NOT_OBSERVED` here.
- The design record's `introducing_commit` value (see `NB-RR2-3`).

## 8. Verdict

**`RR2_BLOCKED`**

Three material blockers, all re-derived from the frozen bytes:

1. `MB-RR2-1` — `P22` unguarded; `§14.2`'s completeness claim false, `P23`/`GATE_COVERAGE_INCOMPLETE` fires,
   `V-10` fails, and `:1075` contradicts `§5.2`'s assignment of the coverage clause.
2. `MB-RR2-2` — `§12.3` names `P24` where `§5.2` names `P25`; `§3.3` names `V-5` where `V-4` counts, and
   `V-12` for an invariant count `V-12` does not perform.
3. `MB-RR2-3` — ledger §11 `:329` and `:338` record measurements that do not reproduce (`21` vs `20`;
   `29/29` vs `28/29`).

**Positively certified within this lane's scope:** items 1, 2, 3, 4, 5, 6, 7, 8, 9 and 10 all return
`POSITIVE_CONFIRMATION` / "conflict absent" / "A′ unaltered" on the merits — the design-ruling record's
identity, authority, scope, validity, supersession/revocation semantics, exclusions and self-reference
avoidance; its per-item provenance classes and its refusal of `CRYPTOGRAPHIC_OWNER_ATTESTATION`; the §5
`NOT_APPLICABLE` declarations; the absence of any live `OD-1(b)` branch with **zero category-(c)**
occurrences; B1's unconditionality on the verifier-derived extraction with a byte-consistent normative
constant; the verifier-derived authority tuple with `S3` echo-only and fail-closed `P1`/`P2`; the future
runtime policy decision's separation; the forward-only, history-preserving, digest-free state
reconciliation with the two homonymous `OD-1` surfaces kept apart; the absent higher-authority conflict; and
the invariance of A′.

No remediation, edit, plan, build, signing, probe, network, model download, dependency install, protected
media access, Gate promotion, destructive Git, push or nested delegation was performed. Exactly one file was
written and committed: this memo.
