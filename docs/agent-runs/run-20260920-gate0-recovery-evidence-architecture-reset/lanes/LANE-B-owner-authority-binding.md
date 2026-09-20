# LANE-B — Owner Authority / OD Binding Model for the Generation-B Baseline Branch

**Lane:** `run-20260920-gate0-recovery-evidence-architecture-reset` / `LANE-B`
**Task:** design the mechanism by which an owner ruling (OD-1) becomes an **immutable, generation-external
input** to the reproducibility-recovery design's generation B, and answer the nine assigned questions.
**Task class:** architecture / authority. No owner decision is taken here.

---

## 0. Preflight tuple (`SUBAGENT_LANE_PROTOCOL.md` §4.1)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-B
branch=agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-B
base_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
head_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-B-owner-authority-binding.md
```

`head_sha == base_sha` → preflight **PASSES**; `branch != main`; the worktree is the assigned lane
worktree, not the canonical main worktree. `git -C <lane> status --porcelain` was **empty** at start
(observed). No `BLOCKED` condition fired.

**Isolation disclosure (setup only).** The assigned run directory
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/` did **not** exist inside the
lane worktree at start (`ls` → `No such file or directory`), although an untracked sibling exists in the
canonical worktree. `mkdir -p` created exactly the two parent directories for the one allowed file. No
tracked path was created or modified by this setup step.

## 0.1 Identity, model, scope

- **Declared model / reasoning:** `deepseek-flash` / `high`. `AGENTS.md` rule 21 assigns `high` to
  architecture and authority work; this lane accepts that depth. No nested delegation was used
  (hard constraint honoured: this memo is the sole artifact; no subagent was spawned).
- **Write scope:** the single path above. Nothing else was created, modified, staged or committed.
- **Read scope as assigned:** `COORDINATOR_STATE.md`; the C² spec; the frozen v3 plan; the recovery
  design; `CANONICAL_CONTRACTS.md`; `GATE_0_EXPERIMENT_CONTRACT.md`; `ASTRA_DECISION_REGISTER.md`; the
  final-recertification closeout and the accepted authority lane `RC1R`; the design-remediation lane
  `R-C`; the 20260913 implementation ledger (Owner Rulings A/B/C); `A-authority-state.md`; the 20260915
  v3 ledger §§"Owner authorization"; `STATE_MAINTENANCE_PROTOCOL.md`; `SUBAGENT_LANE_PROTOCOL.md`;
  `docs/decisions/`; `docs/goals/`; `docs/INDEX.md`.
- **Prohibitions honoured:** no live probe, no `codesign`/build/sign execution, no network or provider
  activity, no model download, no dependency install, no protected/scored media, no push, no spec/plan/
  contract/runtime edit, no Gate promotion, no owner decision taken.
- **Format deviation (disclosed).** The contract's memo target is 350–700 lines; this memo is 861. The
  overshoot is **deliberate and is not padding**: the contract requires (a) nine deliverables, (b) a
  party-by-party evaluation of four candidate ruling artifacts, (c) a `path:line` citation for **every**
  factual claim, and (d) preservation of rejected alternatives with reconsideration triggers. Trimming to
  the upper bound would have required deleting cited evidence or an assigned deliverable, which I judged
  the worse deviation. Dense tables were already compressed twice.

## 0.2 Subject identity — independently re-observed

| Artifact | Claimed identity | Observed at base `8e3ba69` | Result |
|---|---|---|---|
| recovery design | blob `1454b464…`, sha256 `60a96dc0…`, 1593 lines | `git rev-parse 8e3ba69:<design>` → `1454b4649872905ef49d12191ddfaf6e96d0481d`; `shasum -a 256` → `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6`; `wc -l` → 1593 | **MATCH** |
| frozen v3 plan | blob `f6b89017…` | `git rev-parse 8e3ba69:<plan>` → `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | **MATCH** |
| C² spec | "semantic blob `2869bae5…`"; file blob `f0d070f6…` | `git rev-parse 8e3ba69:<spec>` → `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; sha256 `ab8314e4da9d…`; 1805 lines | **file blob MATCH; "semantic blob" `NOT_OBSERVED`** |
| canonical `main` | `e551bec3…` | `git rev-parse origin/main` → `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| lane base | `8e3ba69…` = controller branch tip | `git rev-parse controller/gate0/portfolio-v1` → `8e3ba69b66905c05038dc3c2710bc42315898dfb` | **MATCH** |

**`NOT_OBSERVED` (identity).** The token "semantic blob `2869bae5…`" is asserted by
`COORDINATOR_STATE.md:50`, `:115` and by the design itself at `:85`, but it is **not reproducible by any
`git` command** — the git blob at that path is `f0d070f6…` at this base. I therefore treat `2869bae5…`
as a design-internal "semantic" hash computed by a non-git derivation that no repository artifact
documents, and record it as `NOT_OBSERVED` here. This does not affect any finding below; all citations
to the C² spec are by **section and line number in the `f0d070f6…` file**.

---

## 1. The defect under test (MC-3), re-verified at line level

MC-3 as supplied by the parent: *the design's fail-closed rule is keyed solely on the recorded
`od_1_reading` in A16; A16 is a generation-B-authored artifact; the branch is therefore
producer-electable and a widened generation B is accepted.*

### 1.1 `MEASURED` — the fail-closed rule is keyed solely on A16's `od_1_reading`

- design `:828–829`: "**Fail-closed rule (normative).** The recorded `od_1_reading` **in A16** governs
  which condition generation B must satisfy".
- design `:831–837`: the two branches are keyed on `od_1_reading = "a"` / `= "b"`.
- design `:747` (C7c row): "**B1** (§5.7b): `sha256(A3) == c6e5d058…` **(when the recorded
  `od_1_reading` is `(a)`)**". The B1 predicate is **conditionally evaluated**; when the reading is not
  `(a)`, the row does not fire.
- design `:748` (C7c row): `BASELINE_ANCHOR_NOT_APPLIED` fires only if the reading **is** `(a)` and A16
  lacks a satisfied result, **or** the reading is `(b)` and the supersession record is complete.
- `grep -n "od_1_reading" <design>` → 10 occurrences at `:474, :586, :747, :748, :828, :831, :835,
  :1001` plus the two header rows. **Every consumer reads the same producer-authored A16 field; none
  reads any owner artifact.**

### 1.2 `MEASURED` — the two fields that could have cross-checked it are write-only

`grep -c` over the whole design at this base:

| token | occurrences | where |
|---|---|---|
| `baseline_predicate_binding` | **1** | `:475` — its own definition inside A17 |
| `a17_anchor_ref` | **1** | `:474` — its own definition inside A16 |
| `owner_authorization_ref` | 2 | `:474` (A16 field list), `:836` (the rule that reads it) — both inside the producer's own record |
| `owner_visible_delta` | 2 | `:474`, `:836` — same |

So the design **already has** a field in the anchored artifact A17 that is documented to declare "the
OD-1 path read and, under OD-1(b) only, the owner supersession reference" (`:475`) — and it is
**consumed by nothing**. This confirms the parent's measurement and, more importantly, locates the
repair: the design put the *right* field in the *right* artifact and then wired the predicate to the
*wrong* artifact. This is the same finding the accepted authority lane reached independently as
`RC1R` `N-2`
(`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC1R-authority-provenance-owner-decision.md:88–105`,
`:344–352`).

### 1.3 `MEASURED` — A16 is committed in `S` but excluded from the anchored set and from C7c

- design `:690–692` (C7b): the commit `S` adds "A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15,
  **A16(pre-build)** and A17". **A16 is inside `S`.** ✔
- design `:692`: "The anchored set is **A1, A2, A7, A14, A15 — and A17 itself**". **A16 is not in the
  anchored set.** ✔
- design `:420` and `:743`: C7c re-checks "for each anchored artifact X in {A1, A2, A7, A14, A15} **and
  A17 itself**". **A16 is not in the C7c re-check set.** ✔
- design `:499`: the consumer/creating table confirms A17's post-check set "is exactly A17's anchor set
  {A1, A2, A7, A14, A15} **plus A17 itself**". ✔
- design `:512–515` (§5.4 step 1) repeats the same five-plus-A17 set. ✔

`FROZEN_EVIDENCE_MUTATED_BY_BUILD` is bound to exactly that set (`:999`). Therefore **no predicate in
the design can detect a post-`S` rewrite of A16's bytes.**

### 1.4 `MEASURED` (new) — A16 is *by design* a file that legitimately changes between `S` and `E`

This is the part of MC-3 that most constrains any repair, and it is worth stating explicitly because it
rules out the obvious fix:

- design `:474`: "The **pre-build portion** is committed in `S` (§5.2 C7b); the **result/delta** is
  committed in `E` (§5.2 C12)."
- design `:719` (lifecycle diagram): `E` adds "A3, A10, A11, A12(final), A13, **A16(result/delta)**".
- design `:498`: A16's commit home is "`S` + `E`".

**Consequence (`EDITORIAL_INFERENCE`, but a mechanical one):** simply adding A16 to the anchored set or
to the C7c byte-equality re-check is **not** a valid repair. A byte-equality assertion over A16 at C7c
must fail on **every correct run**, because A16 is specified to be written twice with different content.
That is precisely the defect class the design itself names and repairs as `MB-4`/`E-13` — "a condition
that fired on every correct run" (`:399–401`, `:1349`). A repair that re-introduces it would be
rejected on the design's own standard. The surviving repair options are therefore:

- **(R-a) relocate the branch selector** into an artifact that is authored **once** (A17), and demote
  A16's `od_1_reading` to a *checked echo*; or
- **(R-b) split A16** into a pre-build artifact (frozen, anchored) and a post-build result artifact.

`R-a` is minimal and uses fields the design already defines (`:474`, `:475`) but does not consume. I
recommend `R-a`; `R-b` is retained as an alternative (see §10, and §3.6's reconsideration trigger).
**Neither is executed here** — this lane is `REVIEW_ONLY` and the design is not this lane's to edit.

### 1.5 `MEASURED` (new) — an anchor-graph constraint on any repair (confirms `RC1R` `N-1`)

The accepted authority lane found an unsatisfiable mutual digest cycle: A14's entry list includes A17
(`:472`), A17 carries A14's digest (`:475`), so no ordering inside C7b can produce both
(`RC1R` `:70–86`, verdict `:335–343`).

This constrains the repair **specifically**: `a17_anchor_ref` at `:474` must **not** be populated as a
digest of A17's bytes. If it were, and A16 is inside A14's manifest (`:472`) while A17 references A14
(`:475`), the graph would acquire a **third** cycle `A16 → A17 → A14 → A16`. `EDITORIAL_INFERENCE` on
the cycle consequence; `MEASURED` on the three edges (`:472`, `:474`, `:475`).

**Therefore the repair must place the external ruling reference in A17 (an outward edge to an artifact
outside the generation's graph) and must leave A16 with no outbound anchor edge at all.** A16 becomes a
pure *derived echo*. This is a load-bearing design constraint, not a stylistic preference, and it is the
reason the "obvious" fix of making `a17_anchor_ref` load-bearing is wrong.

### 1.6 `EDITORIAL_INFERENCE` — two independent election channels

MC-3's two stated exploits are not two variants of one bug; they are two distinct channels:

| # | Channel | Mechanism | Enabling condition |
|---|---|---|---|
| E-i | **Authorship** | Record `od_1_reading = "b"` from the start with a fabricated `owner_authorization_ref` | nothing binds the reference to any owner artifact (no consumer; V2 not fireable at Tier 0 — `:1014`, `:962`) |
| E-ii | **Temporal** | Record an honest `(a)`, fail B1, then rewrite the whole A16 file before C7c | A16 is not in the anchored set (`:692`) nor the C7c re-check set (`:743`), and A16 legitimately changes between `S` and `E` (§1.4) |

A mechanism that closes only one channel leaves the defect open. **E-ii is a *temporal* defect and is
closed by anchoring; E-i is an *authorship* defect and is closed only by externalization.** The design
has the anchoring primitive (the commit object `S`) but applies it to evidence and not to the branch
selector; and it has no externalization primitive at all. The model in §§3–9 adds both axes.

### 1.7 `MEASURED` — what the design itself already says about the stakes

- design `:811` — "**B1 is the authoritative baseline-relative anti-widening predicate for generation B
  under OD-1(a)**."
- design `:813–816` — generation-local byte reproducibility is "**necessary but strictly weaker**" and
  "**must not** be recorded, described or accepted as satisfying Step D clause 1 in place of B1".
- design `:818–821` — B1 "detects **baseline-relative read-path widening** (for example the 4-entry form
  becoming the 8-entry form)".
- design `:933` — at Tier 0, B1 is "the strongest of the three" protections on generation B's
  entitlement evidence.
- design `:944–948` — "**One owner decision remains security-relevant** (§10 OD-1): which artifact Step
  D's byte-invariance names."

So the design's own text makes A16's branch selector the gate on its *strongest* Tier-0 security
predicate. MC-3 is therefore a security defect, not a labeling defect.

---

## 2. The hypothesis under test, and the design principle I apply

**Hypothesis:** *the owner ruling is a durable artifact that exists BEFORE generation B starts and is
outside the generation's authorship.*

**Principle I derive from it (the model's core):** a branch-selecting value must satisfy **two
independent invariants**, and MC-3 exists because the design satisfies neither for the selector:

1. **Authorship-externality** — its bytes are authored outside the generation whose behaviour it
   governs, and are recorded before any generation-authored content exists.
2. **Temporal-immutability** — within the generation's lifecycle it is authored exactly once, and its
   identity is fixed by a content-addressed object rather than by a path in a mutable tree.

The design satisfies (2) for A1/A2/A7/A14/A15/A17 via the commit object `S` (`:514`) and satisfies (1)
for nothing. The model below supplies (1) from the repository's own canonical pattern and re-uses the
design's existing (2) primitive unchanged.

---

## 3. Deliverable 1 — What artifact represents the ruling?

### 3.1 The repository's existing mechanism — what is and is not already canonical

**`MEASURED`.** The repository has **no canonical artifact home for owner rulings.** Concretely:

| Surface | What it actually is | Evidence |
|---|---|---|
| `docs/decisions/` | One file: `ADR-0001-reference-pack-copy-boundary.md`, an **engineering licensing boundary** ("Accepted for Phase 0"), not an owner authority instrument. Plus `.gitkeep`. | `git ls-files docs/decisions`; ADR-0001 `:1–9` |
| `docs/goals/` | Three **issue goal** records (`issue-10/11/12-…-goal.md`) — task objectives, not owner rulings. | `git ls-files docs/goals` |
| `docs/architecture/ASTRA_DECISION_REGISTER.md` | D01–D30 with a formal schema (ID / Decision / State / Rationale / **Rejected alternatives** / **Reconsideration trigger** / Downstream permission). Self-describes as "**architecture decisions for specification drafting** … not a production implementation plan or runtime validation record", evidence-bounded to baseline `803628d4…`. | `:1–9`, table `:11–43` |
| `docs/agent-runs/<run>/ledger.md` §§"Owner Ruling" | **The actual observed precedent.** Owner Rulings A/B/C are sections inside a run ledger. | `run-20260913-…-implementation/ledger.md:485–523` |
| `run-20260915-…-v3-implementation/ledger.md` §"Owner authorization" | The generation-precedent authorization, as ledger prose. | `:339–341` |
| C² spec revision-history `Authority` column | Owner rulings recorded as **rows** in a frozen document's revision table (rev 2 "four frozen owner rulings"; rev 4 "Direct owner authorization for Task 9"; rev 6 "Owner spec-review ruling on revision 5"). | spec `:26–40` |

**`MEASURED` — the canonical *record shape* does exist, just not for architecture rulings.**
`CANONICAL_CONTRACTS.md` §5 defines a **policy decision** record:

```text
policy_decision_id + authority + decision_time + expires_at
...
approval reference + retention/deletion rule
decision = ALLOW | DENY | EXPIRED | REVOKED
```
(`CANONICAL_CONTRACTS.md:117–125`)

and §1's table states the governing invariant: **"Effective permission is recomputed at use time"**, with
"revocation links" as a required field (`:36`), and the identity graph draws
`Q[Policy decision] -. authorizes .-> T` / `.-> A` (`:20–21`). `:135–139` makes it operational:
*"Dispatch validates a currently effective `ALLOW` decision before producing a non-discovery artifact"*,
*"Any source revision, occurrence context, purpose, artifact type, provider/model/family, or retention
change **requires a new decision**"*, *"Unknown, expired, or revoked policy denies dispatch"*.
`ASTRA_DECISION_REGISTER.md:32` (D19) fixes this as `FROZEN_NOW`:
*"Egress requires an immutable, exact policy decision consumed at dispatch"*, reconsideration trigger
*"None for fail-closed rule"*. `GATE_0_EXPERIMENT_CONTRACT.md:93` lists `policy_decisions.jsonl` as
**required artifact #2**, and `:14` states *"The owner approves corpus/policy before execution and signs
the promotion record after …"*.

**`EDITORIAL_INFERENCE` — the significance.** The repository already contains a canonical, frozen,
owner-authorship-shaped mechanism whose entire purpose is *"an immutable, exact decision, recorded before
use, consumed at dispatch, recomputed for effectiveness at use time, superseded only by a new
decision"*. That is **structurally identical** to what OD-1 needs. What is missing is not a concept but
an **instantiation** of it for owner *architecture/authority* rulings: there is no
`docs/<authority path>` artifact with a ruling id, a digest, and a machine-checkable selected branch.

### 3.2 Candidate (i) — a new dedicated tracked ruling artifact under an authority path

**Recommendation (not a decision):** create a gate-scoped ruling home and instantiate the §5
policy-decision shape in it. Recommended shape:

```text
path:   docs/gates/gate0/rulings/<RULING_ID>.md
RULING_ID:  OD-<n>-<slug>            e.g. OD-1-baseline-byte-invariance-artifact
fields: ruling_id; ruling_type (A/B | YES/NO); subject; questioned_artifact;
        selected_branch; rejected_branch; scope (generation_id | "STANDING");
        baseline_value (for (a)); superseded_value / replacement_value / owner_visible_delta (for (b));
        decision_time; authority (owner identity as recorded in the commit);
        supersedes: <RULING_ID|none>; superseded_by: <RULING_ID|none>;
        applicable_spec / applicable_plan blobs; retention rule
```

**Why `docs/gates/gate0/rulings/` and not the other plausible paths:**

| Candidate path | Verdict | Reason (evidence) |
|---|---|---|
| `docs/gates/gate0/rulings/` | **recommended** | Gate-scoped, sibling to the Gate-0 formal state surface `docs/gates/gate0/COORDINATOR_STATE.md`; clearly **outside** `docs/agent-runs/**` (which is producer/run-owned — `SUBAGENT_LANE_PROTOCOL.md:60–62`, and see §3.4) and outside `docs/architecture/**` (the pre-Gate-0 architecture handoff, `AGENTS.md` rule 2). |
| `docs/decisions/` | **reject** | No authority declaration exists for it; its only precedent is an engineering licensing ADR (`ADR-0001`). Putting a Gate-0 security branch selector there would create a second, undeclared authority surface. |
| `docs/architecture/` | **reject** | `AGENTS.md` rule 2 and `docs/INDEX.md:38–39` name it as the *current architecture handoff*. `ASTRA_DECISION_REGISTER.md` is explicitly a spec-drafting register bounded to an old baseline; adding a Gate-0 Stage-B branch ruling there duplicates a home and is exactly the `MB-1` "second, drift-prone anchor home" defect class (`COORDINATOR_STATE.md:158–163`, `:138–152`). |
| `docs/audits/` | **reject** | Holds the *design* under remediation. An authority input must not live inside the artifact it governs. |
| new top-level `docs/rulings/` | **retain as alternative** | Defensible if the owner intends rulings to be gate-agnostic. Reconsideration trigger: the owner rules that a ruling must be reusable across gates. |

**Machine-readable form.** The design's own convention is "Frozen observation artifacts retain verbatim
bytes; new records use canonical JSON" (`:455`). I recommend the ruling be **Markdown carrying one
canonical-JSON fenced block** whose bytes are the digest subject, so that the human-readable rationale
and the machine-checked selection cannot diverge.

### 3.3 Candidate (ii) — an owner-authored commit on canonical `main` (or the controller branch)

**Verdict: partially adopt — the commit is the *identity*, not the *content*.**

`MEASURED` constraints:

- `COORDINATOR_STATE.md:6` — the coordinator "**MAY NOT** … MERGE DIRECTLY TO CANONICAL MAIN".
  Therefore the coordinator cannot legitimately place the ruling on `main`; only the owner can. That is
  a *feature* for this model (it puts the ruling on the one surface the coordinator may not write) and a
  *cost* (it requires an owner git act outside the normal lane flow).
- The generation-B work happens on `controller/gate0/portfolio-v1`, and generation B's pre-build anchor
  `S` has parent `H`, the pre-existing substantive head (`:690`, `:710–715`). So for the ruling to be
  **reachable and prior inside the generation's own history**, its commit must be an **ancestor of `H`**.

**Recommendation (not a decision):** the ruling's **content** lives in the tracked artifact of §3.2; its
**identity** is the commit SHA that introduces it, and the binding is
`git merge-base --is-ancestor <R> <H>`. Whether `R` is authored on `main` and merged to the controller
branch, or authored directly on the controller branch with the owner's git identity, is an **open owner
decision** (§13, `OPEN-B1`). This lane notes only that the `main`-authored form is the stronger one
because `main` is the surface the coordinator is forbidden to write (`COORDINATOR_STATE.md:6`), and
`origin/main` is verified unchanged at `e551bec3…` (`COORDINATOR_STATE.md:122`; re-measured here).

### 3.4 Candidate (iii) — the existing `decisions/` / `goals/` / `ASTRA_DECISION_REGISTER` surfaces

Rejected in §3.2, with one nuance worth preserving: `ASTRA_DECISION_REGISTER.md`'s **schema** (ID /
Decision / State / **Rejected alternatives** / **Reconsideration trigger** / Downstream permission) is
the best existing *field* precedent in the repository and should be **borrowed** for the ruling
template — especially `Rejected alternatives` and `Reconsideration trigger`, which force the owner to
record what was *not* chosen. Borrow the schema; do not reuse the file.

`docs/goals/**` is rejected outright: goal records are task objectives, and
`STATE_MAINTENANCE_PROTOCOL.md:27–34` assigns them to the execution controller
("Owns task-local execution evidence only"), i.e. the producer. An authority input owned by the producer
reproduces MC-3 exactly.

### 3.5 Candidate (iv) — reuse Owner Ruling B as precedent

**Verdict: adopt as *procedural* precedent; reject as the *artifact*.**

Owner Ruling B (`ledger.md:493–506`) is genuinely useful and I use it twice in this memo:

- it establishes that **the frozen historical plan is not rewritten** when authority changes — *"The
  frozen historical implementation plan is **not** rewritten"* (`:503–505`), which is the justification
  for answering Deliverable 9 with "no plan revision" (§11);
- it establishes that an owner ruling **can** ratify a supersession of frozen *text* while leaving the
  frozen blob byte-identical (`:495–499`).

But as an **artifact**, Ruling B is recorded **inside the run ledger of the run it ratifies**
(`run-20260913-…-implementation/ledger.md`). That ledger is authored by the same controller that ran
the generation, and `SUBAGENT_LANE_PROTOCOL.md:62` states subagents must not edit the shared run ledger
precisely because it is the producer's own record. Adopting that home unchanged would move MC-3 up one
level: the branch selector would then be "prose in a document the producer writes".

**Rejected alternatives and reconsideration triggers (consolidated):**

| Rejected form | Reason | Reconsideration trigger |
|---|---|---|
| Run-ledger section (the actual precedent) | Producer-authored and mutable; no id, no digest, no machine-checkable selection | The run ledger becomes owner-write-only and immutable by a mechanism the verifier can check |
| `ASTRA_DECISION_REGISTER.md` row | Second home for a gate-scoped value; register is baseline-bounded and spec-drafting-scoped (`:1–9`) | Owner re-scopes the register to include Gate-0 runtime-authority decisions |
| `docs/decisions/` ADR | No authority declaration; ADR-0001 is a licensing boundary | Owner declares `docs/decisions/` the authority path for owner rulings |
| Plan revision 10 as the carrier (design M2, `:1104–1108`) | The frozen plan is deliberately not rewritten (`ledger.md:503–505`; design M1 `:1102–1103`); and a plan is a *producer* artifact | Owner rules that the plan is the authority carrier (would then need an owner-authored plan revision, not a coordinator-authored one) |
| Spec revision as the carrier | Spec revisions are owner-approved but coordinator-drafted (`spec:26–40`); the carrier would still be producer-authored text | An owner-authored spec revision mechanism exists |
| C² spec unchanged | — | **Not rejected**: under OD-1(a) no spec revision is required (§11) |

---

## 4. Deliverable 2 — When must it exist? (the required ordering)

**Normative ordering, stated as a chain:**

```text
R   owner ruling commit  — reachable from H; authored outside generation B
│
H   pre-existing substantive head that generation B freezes
│
S   pre-build anchor commit (A17 records R's ruling_id + commit + sha256; A16(pre-build))
│
E   single evidence-package commit (A16 result/delta; A11 including the C7c result)
```

**Constraints (each expressive of one invariant):**

1. **`R` must be an ancestor of `H`**: `git merge-base --is-ancestor R H` must succeed ⇒ `R` is strictly
   earlier than **all** generation-B-authored content, since every generated artifact enters at `S`
   (whose parent is `H`) or `E` (whose parent is `S`). Evidence for the `S`/`E` structure: `:690–692`,
   `:710–720`, `:423`.
2. **The reference is authored once, at `C7b`** — `A17` is created at `C7b` and committed in `S`
   (`:475`, `:499`), i.e. **before any build or sign runs** (`:417`, `:690`). This is the design's
   existing pre-build freeze, reused unchanged.
3. **`R` must precede the artifact that references it**: `C7b` < `C9` < `C7c`; A17 is in `S`. Therefore
   `R < H < S < E` and the reference cannot exist before `R`.
4. **`R` must be outside the generation's run namespace**: `R`'s path must not resolve under
   `docs/gate0/runs/<generation_b_run_id>/` (the generation-scoped evidence home, `:453`, `:776–777`),
   else the retention audit's own rule is inverted.
5. **`R` must be resolved at its commit, not at its path** — the design's own rule generalized:
   *"read the anchored values from the commit object (`git cat-file -p S:<path>`), never from a
   working-tree or ledger copy"* (`:514`; also `:698–704`).

**Named requirement (one sentence):**
> The owner ruling `R` must be committed to a durable authority ref, reachable from the pre-existing
> substantive head `H` that generation B freezes, **before** generation B authors any content — and its
> ruling id and byte digest must be recorded in `A17` at `C7b`, inside the pre-build anchor commit `S`.

This is **strictly stronger** than the design's current implicit ordering (which has none), and it is
**strictly weaker** than requiring a specific ref (which is left open, §13 `OPEN-B1`).

---

## 5. Deliverable 3 — Who owns it?

**`MEASURED` ownership rules.**

- `STATE_MAINTENANCE_PROTOCOL.md:11` — the highest layer is **"Explicit current user authorization"**.
  `:19` — conflicts are resolved by moving **upward** in that list.
- `STATE_MAINTENANCE_PROTOCOL.md:27–34` — the execution controller **"Owns task-local execution evidence
  only"** and **"SHOULD NOT normally update the global … handoff as part of its own success claim. This
  avoids self-attestation and closeout-SHA recursion."**
- `STATE_MAINTENANCE_PROTOCOL.md:38–49` — an **independent reconciliation agent** verifies terminal
  claims against repository evidence and updates the global state; **"ChatGPT is the preferred default
  reconciliation owner"**, or a dedicated verification agent.
- `SUBAGENT_LANE_PROTOCOL.md:72–77` — every lane is `REVIEW_ONLY` or `CANDIDATE_WRITE`, and
  **"If required work exceeds the assigned write scope, the child records a request/blocker instead of
  widening its own authority."**
- `SUBAGENT_LANE_PROTOCOL.md:60` — lane output lives under `docs/agent-runs/<run_id>/lanes/`.
- `COORDINATOR_STATE.md:169–182` shows the repository treating "the design author also annotates the
  state surface" as a defect class (`MB-1`, `FC4`) and repairing it with a **separate,
  exclusive-ownership** reconciliation lane.

**Ownership assignment (recommendation, not a decision):**

| Actor | May do | May **not** do |
|---|---|---|
| **Owner** (the human user) | **Authors the ruling's content** (selects the branch); commits `R`; is named in `R.authority` | Delegate the *selection* to a coordinator or lane |
| **Coordinator / main agent** | Presents the question in a template with **both** branches and their consequences; **transcribes** the owner's selection verbatim; commits the transcription | **Select** the branch; paraphrase it; add a field the owner did not state; edit `R` after freeze |
| **Independent reconciliation agent** | Resolves `R` from git history; verifies precedence, digest and branch consistency; reports divergence as a finding | Author `R`; adjudicate the branch |
| **Any lane** (incl. this one) | Read `R`; report a resolution failure as a `REVIEW_ONLY` finding | Author or amend `R` (would require widening its authority, which `SUBAGENT_LANE_PROTOCOL.md:77` forbids) |
| **The generation's producer** | Reference `R` in `A17`; echo it in `A16` | Be the sole source of the branch value |

**Why this matters, honestly.** If the coordinator both *drafts* and *commits* the ruling, then the
coordinator's `R.authority` field is a self-attestation of the same kind the repository already treats as
a limitation (spec §42; design §9 `R1` `:1022`). The table above reduces — but does not eliminate — that
risk by requiring an owner act and an independent read. The residual is recorded in §10 (`B-R4`) and
§15.

---

## 6. Deliverable 4 — How is its identity bound? (unforgeability, honestly stated)

### 6.1 The binding form

```text
A17.owner_ruling_ref = {
  ruling_id:        "OD-1-baseline-byte-invariance-artifact",
  ruling_path:      "docs/gates/gate0/rulings/OD-1-....md",
  ruling_commit:    "<R>",                  # the introducing commit SHA
  ruling_sha256:    "<sha256 of git cat-file -p R:<ruling_path>>",
  selected_branch:  "a" | "b",              # the resolved value, echoed for cross-check
  baseline_value:   "c6e5d058…"             # required when selected_branch == "a"
}
```

- **Digest subject:** the *bytes of the ruling as they exist in the commit object* `R`, not the working
  tree and not the ledger copy — deliberately the same form the design already uses for its anchors
  (`:514`).
- **Digest algorithm:** `sha256`, and the **git blob SHA** as a second, cheap cross-check (both are
  available from the same object; the design already records both forms for the design itself —
  `COORDINATOR_STATE.md:141–143`).
- **Where recorded:** **`A17`** (`signer-input-anchors.json`), which the design already defines as the
  pre-build anchor carrier and already documents as carrying "the declared `baseline_predicate_binding`
  (the OD-1 path read and, under OD-1(b) only, the owner supersession reference)" (`:475`). This is a
  **population of an existing, unconsumed field**, not a new artifact.
- **Absolute prohibition on the obvious wrong fix:** `A16` must **not** carry a digest of `A17` (see
  §1.5); the repair is to give A16 **no** outbound anchor edge and make `A16.od_1_reading` a checked
  echo of `A17.selected_branch`.

### 6.2 What is genuinely achievable — and what is not

**`NOT achievable` (stated plainly, with the decisive measurement):**

- **Cryptographic non-repudiation of an owner act.** Spec §42 is explicit: *"The current envelope does
  not provide cryptographic attestation of every child-authored observation. Self-attested worker data
  is **not** cryptographically attested, and no receipt, report, or interface may describe it as such."*
  (spec `:1544–1548`). The design repeats this as `R1` — *"Self-attested producer data is not
  cryptographically attested (spec §42)"* — closing it *"alters the entitlement inventory C13 reads → a
  §42 reconsideration trigger"* (`:1022`).
- **This lane measured why, and the measurement is stronger than the disclosure.** There is **no
  owner-act attestation surface, and today no working commit attestation at all**:

  | Measurement | Observed |
  |---|---|
  | `git config --get commit.gpgsign` | `true` (from `/Users/yusuf/.gitconfig`) |
  | `git config --get gpg.format` | `ssh` |
  | `git config --get user.signingkey` | an SSH public key, in the **shared** global config |
  | `git log -1 --format='%G?' 8e3ba69`, and the 5 commits below it | **`N` — unsigned** in every case (despite `gpgsign=true`) |
  | `gpg.ssh.allowedSignersFile` | **not configured**; `git log --show-signature` errors *"gpg.ssh.allowedSignersFile needs to be configured and exist for ssh signature verification"* |
  | `git config user.name` / `user.email` | `Centaurioun` / `86323645+Centaurioun@users.noreply.github.com` — **one identity for all actors**, so even a valid signature would not distinguish owner from coordinator |
  | `git ls-files \| grep -iE 'gpg\|sigstore\|cosign\|\.asc$\|\.sig$'` | no attestation surface for rulings (the only `attest*` hits are runtime app-sandbox attestation: `RunnerAttestation.swift`, `launcher_attestation.py`) |

  So the repository cannot currently distinguish an owner-authored commit from a coordinator-authored
  one by any cryptographic means, and cannot even *verify* an SSH-signed commit if one were produced.
  **Any design that claims "the ruling is unforgeable because it is an owner commit" is making a claim
  the repository cannot deliver.** This memo therefore does not make it.
- **Resistance to a colluding or compromised coordinator with write access to the authority ref.** Such
  an actor can author a ruling-shaped commit that is prior to `H`, carries a valid digest, and selects
  branch `(b)`. No in-repository mechanism distinguishes it from an owner-authored one by bytes alone.

**`Achievable`, and sufficient to close MC-3's two channels:**

| Property | What it closes | Why it holds |
|---|---|---|
| **Reference, not free text** — the branch value is a *resolved* digest reference | E-i's "fabricated owner reference" variant | A fabricated reference names a commit that does not exist (`OWNER_RULING_UNRESOLVABLE`), does not contain the ruling at the named path, or whose bytes do not match the recorded digest (`OWNER_RULING_DIGEST_MISMATCH`) |
| **Precedence** — `git merge-base --is-ancestor R H` | E-i's "author the ruling *after* seeing the build result" variant; and any replay of a mid-generation ruling | A ruling authored after `H` is not an ancestor of `H` (`OWNER_RULING_NOT_PRIOR`) |
| **Anchoring** — the reference lives in `A17`, committed in `S`, re-checked at C7c against `git cat-file -p S:<A17>` | **E-ii entirely** — the post-B1-failure rewrite of the selector | A16 is no longer the governor; A17's bytes are compared against the immutable commit object (`:743`) |
| **Echo consistency** — `A16.od_1_reading` must equal `A17.selected_branch` | Silent divergence between the anchored selector and the record the rest of the design reads | `OWNER_RULING_BRANCH_CONFLICT` |
| **Specificity** — the ruling must name scope, baseline value, and (for (b)) the two values and the delta | Vague or partially-usable rulings; the "empty supersession" path | `OWNER_RULING_SCOPE_MISMATCH`, `OWNER_RULING_SUPERSESSION_INCOMPLETE` |
| **Attribution + independent read** — `R.authority` is recorded and an independent agent resolves `R` | Nothing mechanically — but it converts a *silent* producer election into an **attributed, dated, visible** act | `STATE_MAINTENANCE_PROTOCOL.md:38–49`; `COORDINATOR_STATE.md:169–182` |

**Honest characterization (one sentence, to be carried into any design revision verbatim):**
> The binding makes the branch selector **unforgeable by generation B's own content** and
> **detectable by an independent reader**; it does **not** make it tamper-proof against a colluding
> writer of the authority ref, because the repository cannot cryptographically attest an owner act
> (spec §42; design §9 `R1`).

---

## 7. Deliverable 5 — How does a verifier resolve it?

### 7.1 Resolution procedure (normative, to be added to C7c and re-asserted at C7b)

Resolution must read the ruling **from a source other than the generation's own content**:

1. **Read the reference from the anchored artifact.** Read `A17` as `git cat-file -p S:<A17>` — from the
   commit object, per the design's own rule (`:514`) — and extract `owner_ruling_ref`.
2. **Resolve the ruling from repository history, not from the generation's tree.** `git cat-file -p
   <R>:<ruling_path>` where `<R>` is `owner_ruling_ref.ruling_commit`. Fail if the object or path does
   not resolve.
3. **Verify byte identity.** `sha256(git cat-file -p <R>:<ruling_path>) == owner_ruling_ref.ruling_sha256`,
   and cross-check the git blob SHA.
4. **Verify precedence.** `git merge-base --is-ancestor <R> <H>` must succeed, where `H` is the parent of
   `S` (the design already knows `H`; `S`'s parent rule is `:690`).
5. **Verify scope.** The ruling's `scope` must match this generation's identity, or be explicitly typed
   `STANDING`.
6. **Resolve the effective branch.** Compute `resolved_branch` from the ruling's bytes — never from
   `A16` and never from any generation-authored field.
7. **Verify the echo.** `A16.od_1_reading == A17.selected_branch == resolved_branch`, and
   `A16.step_d_clause_1_disposition` consistent with it (the design already imposes this obligation at
   `:586`).
8. **Detect post-freeze supersession.** If the authority path `<ruling_path>` has, at the verification
   time, a ruling that supersedes `<R>` (by `supersedes: <ruling_id>`), then the generation must either
   (i) have referenced the superseding ruling instead, or (ii) carry an explicit
   `supersession_accounting` record. Absent that → fail closed. *(A later edit of the **file** at the
   path is not itself a failure — the pinned commit governs — but it must be surfaced.)*
9. **Apply the resolved branch.** If `resolved_branch == "a"`: evaluate B1 unconditionally.
   If `resolved_branch == "b"`: evaluate the supersession-completeness predicate (§9).

**Assigned stage.** All new codes are **bound to `C7b`** (pre-build — so a missing ruling stops *before*
any build or sign, which is strictly better than the design's current post-build-only enforcement) and
**re-asserted at `C7c`** (where `A3` exists and the resolved branch is applied). The "bound to X;
re-asserted Y" idiom already exists in the design for `RENDER_INPUT_NOT_FROZEN` / C7a+C7c (`:995`) and
`SIGNING_ENTITLEMENTS_NOT_FROZEN` (`:997`), so this preserves the design's own single-stage binding
invariant (`:444–451`).

### 7.2 Failure codes required

| Code | Stage | Meaning | Effect |
|---|---|---|---|
| `OWNER_RULING_ABSENT` | C7b (re-asserted C7c) | `A17` carries no `owner_ruling_ref`, or it is present but names no ruling | stop — generation B has no external branch authority |
| `OWNER_RULING_UNRESOLVABLE` | C7b (re-asserted C7c) | the recorded `ruling_commit`/`ruling_path` does not resolve in repository history | stop — the reference is fabricated or the durable home is gone |
| `OWNER_RULING_DIGEST_MISMATCH` | C7b (re-asserted C7c) | resolved ruling bytes ≠ recorded digest | stop — the ruling was amended or the reference was retargeted |
| `OWNER_RULING_NOT_PRIOR` | C7b (re-asserted C7c) | `R` is not an ancestor of `H` | stop — ordering violated; the branch may have been chosen after generation-B content existed |
| `OWNER_RULING_SCOPE_MISMATCH` | C7b (re-asserted C7c) | ruling's scope does not name this generation and is not `STANDING` | stop — stale or replayed ruling |
| `OWNER_RULING_BRANCH_CONFLICT` | C7b (re-asserted C7c) | `A16.od_1_reading` ≠ `A17.selected_branch` ≠ `resolved_branch` | stop — the consumed selector disagrees with the anchored, external one |
| `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` | C7b (re-asserted C7c) | a later ruling supersedes `R` and the generation carries no accounting for it | stop — silent drift after freeze |
| `OWNER_RULING_SUPERSESSION_INCOMPLETE` | C7c | `resolved_branch == "b"` but the ruling lacks `superseded_value`, `replacement_value`, or a non-empty `owner_visible_delta`; or `A16`'s supersession fields do not resolve to the ruling's | stop — the weakening is not owner-visible (this **generalizes V2**, whose current subject is A16's self-authored record only — `:1014`) |

**Note on `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (V2).** V2 is retained; the new
`OWNER_RULING_SUPERSESSION_INCOMPLETE` is the *external* half of the same guard. V2 remains
"declared but not step-bound" and not fireable at Tier 0 (`:1014`, `:962`) — that is unchanged by this
memo, and it means the **external** half must be the one that is implemented, not an optional extra.

---

## 8. Deliverable 6 — How does OD-1(a) force B1?

**The mechanism, in one line:** the antecedent of the B1 predicate is computed by the verifier from
**bytes that are outside generation B's authorship and prior to it**; generation B contributes only a
digest-committed *reference*, and the only generation-authored field that previously gated the predicate
(`A16.od_1_reading`) is downgraded to a checked echo.

Formally, replacing design `:828–837`:

```text
resolved_branch := branch_selected_by( git cat-file -p <R>:<ruling_path> )      # external, prior, digest-verified
REQUIRE  resolved_branch == A17.selected_branch                                 # else OWNER_RULING_BRANCH_CONFLICT
REQUIRE  A16.od_1_reading == resolved_branch                                    # else OWNER_RULING_BRANCH_CONFLICT
IF resolved_branch == "a":
    REQUIRE sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
        else BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE
    REQUIRE A16.b1_result == "SATISFIED"
        else BASELINE_ANCHOR_NOT_APPLIED
```

**Why no generation-authored field can suppress it:**

1. The antecedent is `resolved_branch == "a"`, and `resolved_branch` is a function of `R` alone. `R` is
   resolved at a commit SHA recorded in `A17`, which is itself anchored in `S` and re-checked at C7c
   (`:743`). No artifact authored *after* `S` participates in the antecedent.
2. To make `resolved_branch != "a"` a producer must point at a **different, prior** ruling selecting
   `(b)`. That is not a generation-authored field — it is a commit that existed before the generation and
   is therefore an **owner-visible act** (channel E-i becomes "commit a fake owner ruling before
   starting", a categorically different and attributable act, not a JSON edit).
3. `A16.od_1_reading` cannot suppress it: if it says `(b)` while `resolved_branch` is `(a)`,
   `OWNER_RULING_BRANCH_CONFLICT` fires. If it says `(a)`, B1 is evaluated. Either way B1 is not
   gated on a generation-authored value.
4. `A17.selected_branch` cannot suppress it either: `A17` is authored once pre-build and its bytes are
   compared to the commit object at C7c. A mismatch between `A17.selected_branch` and `resolved_branch`
   fails closed.
5. The design's own weakeners cannot be substituted: `BASELINE_ANCHOR_NOT_APPLIED` already fires on
   "a reading of `"a"` whose only clause-1 evidence is generation-local byte reproducibility"
   (`:832–834`), and generation-local reproducibility remains "strictly weaker" (`:813–816`), unchanged.

**Therefore, under OD-1(a), there is no generation-authored field whose value can suppress B1.** The
only way B1 is not evaluated is a prior external ruling selecting `(b)` — which is the OD-1(b) path and
is governed by Deliverable 7. **This closure is conditional on OD-1(a) being the owner's selection; this
memo does not make that selection.**

---

## 9. Deliverable 7 — How does OD-1(b) permit supersession only with explicit authority?

**Minimum evidence a valid supersession requires** (all of the following, or the supersession is
inadmissible):

1. **A separate ruling artifact** with its **own** `ruling_id` (e.g. `OD-1b-generation-b-supersession`),
   not an edit of `OD-1`'s file. (Rationale: `CANONICAL_CONTRACTS.md:137–138` — *"Any … change requires
   **a new decision**"*.)
2. **An explicit `supersedes: <original ruling_id>`**, and the original ruling must be the one generation
   B's `A17` references. A supersession that does not name its predecessor is inadmissible.
3. **`superseded_value`** = the historical baseline constant `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`
   verbatim.
4. **`replacement_value`** = the pass condition that replaces B1 **or** the explicit statement that no
   baseline-relative predicate remains. Silence is inadmissible.
5. **`owner_visible_delta`** — non-empty prose stating precisely which protection is lost. Minimum
   acceptable content: that the only baseline-relative read-scope-widening detector is removed, that
   generation-local byte reproducibility is strictly weaker (`:813–821`), and that after the
   supersession the residual protections are A14/A2 raw-value binding and C9's four-key **denylist**
   (not allowlist closure — `:1004`, `:929–935`).
6. **Scope and identity**: `applicable_generation_id` and the `applicable_spec`/`applicable_plan` blobs.
7. **Provenance**: `decision_time`, `authority`, and a commit `R'` that is **also** an ancestor of `H`.
8. **Corroboration of the historical value**: `historical_value_retained` must equal the value recorded in
   generation A's sealed record, whose sealing is `OD-2`'s subject (`:1064–1074`). Without `OD-2`, the
   "retained historical value" has no independent anchor.

**Who must author it:** the **owner** (§5), on the same authority path, under the same commit-identity
rule. A coordinator may transcribe; no lane may author (SUBAGENT_LANE_PROTOCOL.md §4, `:77`).

**Where it lives:** the same ruling home as §3.2, as a *new file*, with the original ruling's
`superseded_by` field updated **in the new ruling's own body** rather than by editing the original —
the original stays byte-identical so that `A17`'s recorded digest remains satisfiable.

**How the verifier detects a fabricated or missing delta:**

| Attack | Detection | Code |
|---|---|---|
| No ruling at all; `A16` self-declares `(b)` | no `owner_ruling_ref` / no resolving commit | `OWNER_RULING_ABSENT` / `OWNER_RULING_UNRESOLVABLE` |
| Ruling exists but is not the referenced one | `ruling_sha256` mismatch | `OWNER_RULING_DIGEST_MISMATCH` |
| Supersession authored mid-generation | `R'` not an ancestor of `H` | `OWNER_RULING_NOT_PRIOR` |
| Delta omitted or empty | emptiness check on `owner_visible_delta` | `OWNER_RULING_SUPERSESSION_INCOMPLETE` |
| `A16` faithful-looking but divergent from the ruling | resolve `A16`'s four supersession fields against the ruling's bytes, not against each other | `OWNER_RULING_BRANCH_CONFLICT` / `OWNER_RULING_SUPERSESSION_INCOMPLETE` |
| Ruling silently amended after freeze | file bytes at the path changed while the pinned commit governs, **and** no supersession accounting | `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` |
| A superseding ruling exists but generation B ignored it | step 8 of §7.1 | `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` |

**Honest limit:** the delta is *owner-visible*, not *machine-verified for sufficiency*. A terse but
non-empty delta passes the emptiness check. Raising the bar (a required minimum field set) is an **open
owner decision** (§13, `OPEN-B4`) — this lane does not set it.

---

## 10. Deliverable 8 — Second-order risks of this design (attacking my own model)

| # | Risk | Does the ruling become a mutable-after-freeze node? | Failure direction | Disposition / mitigation | Reconsideration trigger |
|---|---|---|---|---|---|
| **B-R1** | **New coupling**: generation B now depends on a pre-generation authority artifact. A missing/late ruling blocks an otherwise-correct run. | No — it is *prior*, by construction | **Fail closed (stop before build at C7b).** Safe direction; workflow delay, not security loss | Accepted. The alternative (producer-electable branch) is strictly worse. Cost is an owner-act serialization | If ruling latency materially blocks a legitimate run, consider a **`STANDING`** ruling class (see `OPEN-B2`) |
| **B-R2** | **Single point of failure / authority concentration.** `R` becomes the one node whose compromise elects the weak branch. | Yes, *going forward*: a later commit could add a superseding ruling | Fail closed once a supersession is detected (`OWNER_RULING_SUPERSEDED_AFTER_FREEZE`) | Pinning by commit SHA makes the *referenced* bytes immutable; `superseded_by`-as-new-file keeps the original satisfiable | A future owner ruling that permits in-place amendment — which this model should then forbid explicitly |
| **B-R3** | **The path is mutable even though the commit is not.** The ruling *file* at `<ruling_path>` can change after `S`. | Yes at the path; no at the commit | If the model pinned only the path, this would be a silent bypass; pinning the commit closes it, and the path-level divergence is surfaced | **Mitigation required:** never resolve by path alone; always `git cat-file -p <R>:<path>`, and separately report path-tip divergence | None — path-only resolution must remain forbidden |
| **B-R4** | **Colluding/compromised coordinator with authority-ref write access** can author a prior, valid, digest-correct `(b)` ruling. | — | **Not detected.** This is the honest residual | Compensating controls only: (i) the ruling must be an owner act with `R.authority` recorded; (ii) an **independent reconciliation agent** resolves and reports (`STATE_MAINTENANCE_PROTOCOL.md:38–49`); (iii) `main` is a ref the coordinator is forbidden to write (`COORDINATOR_STATE.md:6`); (iv) owner review at approval time | A future cryptographic-attestation mechanism — which per spec §42 `:1544–1548` and design `R1` `:1022` is a **§42 reconsideration trigger**, not a documentation change |
| **B-R5** | **Replay of a reused ruling.** A later generation C references generation B's ruling. | — | Fail closed if the ruling's scope is generation-specific (`OWNER_RULING_SCOPE_MISMATCH`); **legitimate** if the ruling is typed `STANDING` | Make `scope` a required field with no default | `OPEN-B2`: whether standing rulings are allowed at all is an owner decision |
| **B-R6** | **Ruling amended after freeze.** | Yes (see B-R2/B-R3) | Detected as `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`; must **not** punish the honest pinned-reference case | Distinguish "pinned commit satisfies the digest" (pass) from "a newer ruling exists unaccounted for" (fail) | If B-R2's mitigation is adopted, this becomes the primary drift detector |
| **B-R7** | **Offline/git-history dependency.** `git cat-file` requires the ruling objects to be present. A shallow or pruned clone cannot resolve `R`. | — | Fail closed (`OWNER_RULING_UNRESOLVABLE`) | Acceptable for a local-only Gate-0 pipeline. Record that a shallow clone is not a valid verification environment | If verification moves to a CI surface with shallow fetches |
| **B-R8** | **Drafting capture (social).** The coordinator drafts the ruling text for the owner to sign; the draft can pre-shape the selection. | — | Not mechanically detectable | **Mitigation required:** the template's `selected_branch` must be blank in the draft; the draft must enumerate **both** branches with their consequences (the design already does this well at `:1054–1060`) and must carry a `rejected_branch` field (borrowed from `ASTRA_DECISION_REGISTER.md`'s `Rejected alternatives` column discipline) | None — keep the blank-field rule |
| **B-R9** | **New failure-mode surface.** Eight new codes, all bound to C7b/C7c, widen the fail-closed set. | — | Fail closed | Accepted. This is a *strengthening* in the design's own vocabulary (compare V1/V2's framing, `:894–914`). It must be disclosed as a **Tier-1 implementation cost**, not claimed as free | If the owner chooses Tier 0 only, these codes are **declared but not fireable** — exactly V1/V2's status (`:1013`, `:1014`) — and must be described as such, never as protection |
| **B-R10** | **Interacts with `RC1R` `N-1` (A14↔A17 cycle).** A naive "make `a17_anchor_ref` load-bearing" repair adds a third cycle `A16→A17→A14→A16`. | — | Would make `S` uncreatable | **Mitigation required:** per §1.5, the ruling reference goes in **A17** (outward edge) and A16 gets **no** outbound anchor edge. Any design revision implementing this must fix `N-1` in the same edit, or C7b remains unsatisfiable | `N-1` is unresolved by the design at this base; a revision that adds my mechanism without fixing `N-1` produces an unexecutable lifecycle |
| **B-R11** | **Interaction with `A16`'s legitimate post-build write** (§1.4). | — | Any repair that anchors A16 by byte-equality fires on every correct run | **Mitigation required:** adopt `R-a` (relocate selector) or `R-b` (split A16). Do **not** add A16 to the anchored set | If the design instead splits A16, the split must define which half carries `od_1_reading` and which carries `b1_result` |
| **B-R12** | **The ruling becomes load-bearing for a design that is itself `NOT_CERTIFIED`.** | — | Design churn: correcting the ruling template later becomes an authority event | Acceptable; the design is explicitly a candidate (`:45–46`, `:1547–1550`) | If the design is certified and frozen, template changes acquire the frozen-blob discipline |

**Net assessment (`EDITORIAL_INFERENCE`).** Every new risk's failure direction is **closed** (stop),
except `B-R4`, which is genuinely open and is the same residual the repository already accepts and
discloses at spec §42 / design `R1`. The design converts a **silent** producer election into either a
**closed failure** or an **attributed, independently detectable act**. That is a real and material
improvement, and it is not tamper-proofness.

---

## 11. Deliverable 9 — Authority impact: spec revision, plan revision, or owner ruling + new design?

**Answer under OD-1(a) (the recommended branch) — concrete and cited:**

| Instrument | Required? | Evidence |
|---|---|---|
| **C² spec revision** | **NO** | No v3 ordered-walk predicate (`C1`–`C16`) is touched; no `C13`/`C15`/`C12` change; no precedence or terminal-sweep change. The design's own Tier table puts "owner ruling only" at Tier 0 with **no** authority change (`:961`, `:963`). `spec:1566–1567` maintains `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`; `CANONICAL_CONTRACTS.md` and `GATE_0_EXPERIMENT_CONTRACT.md` are unchanged. The design's spec-layer question states: *"Under OD-1(a) … **no C² specification amendment is required**"* (`:1213–1221`). |
| **v3 plan revision** | **NO** | The frozen plan is byte-identical at `f6b89017…` and is deliberately not rewritten (`design M1 :1102–1103`; Owner Ruling B precedent, `ledger.md:503–505`; the plan is a *producer* artifact). |
| **Owner ruling** | **YES — and it is the enabling instrument** | (i) the **OD-1 selection itself**; (ii) the authorization of this binding mechanism and its ruling artifact home; (iii) the choice of authority ref (§13 `OPEN-B1`). Cite precedent for "owner ruling as the instrument that changes an assertion without rewriting a frozen blob": `ledger.md:493–506`; and for "owner authorizes a bounded scope by ruling": v3 `ledger.md:339–341`. |
| **New design revision** | **YES** | The recovery design is `NOT_CERTIFIED` and explicitly a candidate (`:45–46`, `:1547–1550`, `:23–25`), so it can be revised; nothing here requires or permits editing the frozen spec/plan. The revision must add: `A17.owner_ruling_ref`, the echo rule, the C7b/C7c assertions, and the eight codes — **and must fix `RC1R` `N-1` in the same edit** (B-R10). |
| **Tier-1 implementation work** | **CONDITIONAL — and this is an owner decision** | The predicate's enforcement needs a verifier host surface, exactly as V1/V2 do (`:962`, `:1016`). At Tier 0 the codes are **declared but not fireable** and must be described as such (`:1013`). Whether that work is authorized is `OD-8`'s scope (`:1168–1195`), or a separate grant. |

**Under OD-1(b), additionally:** the narrow C² revision 7 may be required *"only under OD-1(b) combined
with a cross-environment reading of §28"* (design `:1223–1225`), plus a supersession ruling (§9). This
model **composes with** either branch; it does not depend on which is chosen.

**Framing (required).** The mechanism is a **strengthening**: it strictly replaces a producer-authored
selector with a verifier-resolved external reference (`A17`), and strictly adds retained checks — the
same framing the design uses to keep V1/V2 outside `OD-3`'s "does not authorize" list (`:894–914`).

> **The decision is the owner's and is NOT taken here.** This memo does not select OD-1(a) or OD-1(b); it
> does not authorize the mechanism, the ruling path, the authority ref, the new failure codes, or any
> implementation. Every such point is listed as open in §13.

---

## 12. Owner-decision inventory (OD-1…OD-9) — **no decision taken**

Sources: design `:1039–1211`; types re-verified against `grep -nE '^### OD-[0-9]|^- \*\*Type:\*\*'`.
"Class" is my assessment (`EDITORIAL_INFERENCE`), not the design's.

| OD | Subject | Type | What it gates | Class | Needed **before** generation B starts? |
|---|---|---|---|---|---|
| **OD-1** | Which artifact Step D's byte-invariance names — `(a)` the `codesign` extraction of the signed bundle's embedded entitlements, or `(b)` the renderer output (`:1041–1062`) | **A/B** | B1 vs supersession; A16's content; Tier 2; OD-4's recommendation | **SECURITY-BRANCH** — it *is* the branch selector this whole memo externalizes; the design calls it "**One owner decision remains security-relevant**" (`:944`) | **YES — blocking.** It is the value `R` must carry; without it there is no external input to bind |
| **OD-2** | Seal generation A as a terminal failed attempt, no retro-edit (`:1064–1074`) | **Yes/No** | legality of generation B's identity; admissibility of the staged F–J artifacts | **security-adjacent** (custody/hygiene; not a predicate) | **YES.** Generation A's sealed record is the source of `historical_value_retained` / `superseded_value` for the OD-1(b) path (§9 item 8) and the provenance of the B1 baseline |
| **OD-3** | Authorize generation B and fix Step D's assertion for it; mechanism `M1` (owner ruling) or `M2` (plan revision 10) (`:1076–1135`) | **Yes/No + mechanism** | generation B's existence; which instrument carries the authorization | **SECURITY-BRANCH** — M1 is the *instrument class* my model re-founds as a durable artifact; the design corrected M1 precisely because it could be read as superseding B1 (`MB-6`, `E-15 :1351`) | **YES — blocking.** This is literally the generation-B authorization |
| **OD-4** | Which byte object spec §41's entitlement-inventory digest binds; governing `run_config_digest` algorithm (`:1137–1146`) | **A/B** | `C07`/§41 binding; the D-2/D-5 seams | **security-adjacent** — under OD-1(a) largely confirmatory; under OD-1(b) it re-anchors the *same security object*, so it becomes security-branch | **YES.** The design makes its recommendation "**conditional on OD-1(a)**" (`:1144–1146`), so it must be consistent with the ruling from the start |
| **OD-5** | Is a local machine identifier permitted in environment provenance? (`:1148–1151`) | **Yes/No** | A6 provenance completeness | **refinement** | **NO** — A6 is not the branch selector and is authored pre-build either way |
| **OD-6** | Tier 0 vs Tier 1 (`:1153–1161`) | **A/B** | whether any of the new predicates are machine-fireable; V1/V2/allowlist availability | **SECURITY-ADJACENT** — determines whether B1's guards and this model's codes are *real* or *declared*; the design discloses two accepted security-relevant findings left open under Tier 0 (`:1157–1161`) | **YES.** Tier 1 "must land *before* the substantive freeze" if it lands at all (`:973`); and this model's enforcement has the same Tier-1 status (`B-R9`) |
| **OD-7** | Live generation reuses generation B's frozen entitlement bytes, or takes a fresh capture (`:1163–1166`) | **A/B** | live probe authorization inputs | **refinement** | **NO** — it gates the *live* step, which remains separately unauthorized (`:1109–1111`) |
| **OD-8** | Authorize (or decline) the V1/V2 strengthening scope, including a **production caller for the v3 walk** (`:1168–1195`) | **Yes/No** | whether V1/V2 — and any sibling verifier-side predicate — can be implemented | **SECURITY** — it is the grant that makes verifier-derived evidence possible; the design corrects its own earlier claim and calls it "**a required decision, not a merely conditional one**" (`:1170`, `:1189–1195`) | **YES.** Explicitly "needed **now**" (`:1172–1175`). This model's resolution procedure (§7) sits in the **same layer**, so the grant's scope wording must cover it or a separate grant is required |
| **OD-9** | Is the signed bundle retained as tracked evidence? (`:1197–1211`) | **Yes/No** | durable home for the artifact B1 and V1 measure | **SECURITY-ADJACENT** — the design records it as required because §5.1 cl.2 forbids citing an artifact whose only home is untracked scratch (`:1203–1206`; `R10 :1031`) | **NO for B's *start*; YES before `E`.** It must be settled before the evidence package is committed, not before generation B begins |

**Summary counts (my assessment):** security-branch decisions = **OD-1, OD-3**; security = **OD-8**;
security-adjacent = **OD-2, OD-4, OD-6, OD-9**; refinements = **OD-5, OD-7**. Decisions needed **before
generation B can start** = **OD-1, OD-2, OD-3, OD-4, OD-6, OD-8** (six); not needed before start =
**OD-5, OD-7**; needed before `E` rather than before start = **OD-9**. **None is decided, pre-empted or
pre-selected by this memo.**

## 13. Additional open decision points implied by this model — **not taken**

These are *new* decision points this model surfaces. They are **not** part of OD-1…OD-9 and I do **not**
decide them. They are labelled distinctly so they cannot be confused with the existing registration.

| ID | Question | Why it needs an owner ruling | Recommendation (advocacy only) |
|---|---|---|---|
| `OPEN-B1` | **Which ref/commit carries `R`** — canonical `main`, authored by the owner (strongest: `COORDINATOR_STATE.md:6` forbids coordinator writes), or the controller branch with the owner's git identity (cheaper: no merge step)? | It determines what "outside the generation's authorship" *means* operationally and whether a merge is required before `H` | Prefer canonical `main` authored by the owner; require reachability from `H` either way (§4) |
| `OPEN-B2` | **May a ruling be `STANDING` (generation-agnostic) or must it be generation-scoped?** | Determines whether B-R5 replay is a failure or a legitimate reuse | Prefer generation-scoped; permit `STANDING` only by explicit typing |
| `OPEN-B3` | **Is the ruling home `docs/gates/gate0/rulings/` (gate-scoped) or a gate-agnostic `docs/rulings/`?** | It is a new authority path; the owner owns path authority | Prefer `docs/gates/gate0/rulings/` (§3.2) |
| `OPEN-B4` | **Minimum required content of `owner_visible_delta`** — emptiness check only, or a required minimum field set? | Determines how mechanically the "owner-visible" property can be enforced | Prefer a required minimum field set (the three items in §9 item 5) |
| `OPEN-B5` | **Authorize the eight new failure codes and their Tier-1 implementation** — inside `OD-8`'s grant, or a separate grant? | The design's own `OD-8` framing correction (`:1189–1195`) shows this class of question has already caused an authority ambiguity once | Prefer explicit inclusion in `OD-8`'s scope wording, or a named separate grant |
| `OPEN-B6` | **Repair `RC1R` `N-1` (A14↔A17) in the same design revision** as this mechanism, or separately? | `B-R10`: adding this mechanism without fixing `N-1` produces an unexecutable `C7b` | Prefer the same revision, single edit |
| `OPEN-B7` | **`R-a` (relocate the selector into A17; A16 echo) vs `R-b` (split A16 into pre-build and post-build artifacts)** | It changes the artifact set and therefore `A14`'s manifest and the retention audit | Prefer `R-a` (minimal; uses existing fields `:474`, `:475`) |

---

## 14. Commands run and observed results (all read-only; no network, no build, no signing)

```bash
# preflight: HEAD == base == 8e3ba69…, branch = lane branch, status --porcelain empty at start;
# ls of the assigned run dir in the lane -> "No such file or directory" (setup disclosure, §0)
# identity: design blob 1454b464… / sha256 60a96dc0… / 1593 lines; plan blob f6b89017…;
#           spec file blob f0d070f6… (no 2869bae5 in git); origin/main e551bec3…; controller head 8e3ba69…

grep -c 'baseline_predicate_binding' <design>            # -> 1   (:475, its own definition)
grep -c 'a17_anchor_ref' <design>                        # -> 1   (:474, its own definition)
grep -n 'od_1_reading' <design>                          # -> 474,586,747,748,828,831,835,1001
grep -n 'A1, A2, A7, A14, A15' <design>                  # -> 420,475,499,512,692,743,999,1350
sed -n '690,694p;826,838p' <design>                      # A16 in S; anchored set excludes A16; fail-closed rule
grep -c 'A16' <design>                                   # -> 47

git ls-files docs/decisions docs/goals                   # ADR-0001 + .gitkeep ; three issue-goal files
git ls-files | grep -i ruling                            # -> (no output)
git grep -ln 'OWNER_RULING\|owner-ruling\|owner_ruling'  # -> one unrelated lane memo (C1-authority-conformance)
grep -n 'Owner Ruling' docs/agent-runs/run-20260913-.../ledger.md       # -> A :485, B :493, C :508
sed -n '335,345p' docs/agent-runs/run-20260915-.../ledger.md            # -> "Owner authorization: … Tasks 1–20"
sed -n '20,21p;36p;117,125p;135,139p' docs/architecture/CANONICAL_CONTRACTS.md   # policy_decision shape
sed -n '32p' docs/architecture/ASTRA_DECISION_REGISTER.md               # -> D19 FROZEN_NOW
sed -n '14p;93p' docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md        # -> owner approves before execution
sed -n '27,49p' docs/project/STATE_MAINTENANCE_PROTOCOL.md              # -> ownership rules
sed -n '60,115p' docs/architecture/SUBAGENT_LANE_PROTOCOL.md            # -> write modes + §4.1 + :77
grep -n '^## 2[6-8]\.\|^## 4[0-9]\.\|^## 5[0-9]\.' <spec>   # §26:1093 §27:1119 §28:1143 §41:1520 §42:1544 §43:1566 §47:1661 §51:1772
sed -n '1093,1118p;1143,1157p;1520,1548p;1566,1568p;1690,1705p;1775,1783p' <spec>
grep -n 'baseline_predicate_binding\|a17_anchor_ref\|od_1_reading' <RC1R memo>  # same counts; N-2 :88-105, :344-352
grep -n 'no consuming predicate' <R-C memo>                             # FC3 N-5

# attestation surface — decisive for §6.2 (measured, not assumed)
git config --show-origin --get commit.gpgsign     # -> file:/Users/yusuf/.gitconfig  true
git config --show-origin --get gpg.format         # -> ssh
git config --get user.name; git config --get user.email   # -> Centaurioun / 86323645+Centaurioun@…  (one identity)
git log -5 --format='%h %G? %GS' 8e3ba69          # -> N N N N N  (all UNSIGNED, despite gpgsign=true)
git log -1 --show-signature 8e3ba69               # -> error: gpg.ssh.allowedSignersFile needs to be configured
git ls-files | grep -iE 'gpg|sigstore|cosign|\.asc$|\.sig$'   # -> only runtime attestation files
```

No command wrote, staged or committed anything except the single memo path.

---

## 15. Unresolved blockers / `NOT_OBSERVED`

**Blockers (for the parent — this lane returns them, it does not fix them):**

1. **`LANE-B-B1` — MC-3 is confirmed, with two independent channels.** Channel E-i (authorship) and
   channel E-ii (temporal). Evidence §1.1–§1.3, §1.6.
2. **`LANE-B-B2` — the "obvious" repairs are invalid.** Adding A16 to the anchored/C7c re-check set is
   invalid (§1.4, `MB-4` class); making `a17_anchor_ref` a digest of A17 adds a third cycle (§1.5,
   composes with `RC1R` `N-1`).
3. **`LANE-B-B3` — no canonical artifact home for owner rulings exists.** The §5 policy-decision *record
   shape* is canonical and frozen, but there is no instantiation for owner architecture rulings;
   the observed precedent (run-ledger sections) is producer-authored. Evidence §3.1, §3.5.
4. **`LANE-B-B4` — enforcement is Tier-1.** At Tier 0 the eight proposed codes are *declared, not
   fireable* — exactly V1/V2's status (`:1013`, `:1014`). Generation B must not be described as
   ruling-protected unless Tier 1 lands before the freeze (or `OD-8`-equivalent authorization is given).

**`NOT_OBSERVED` (not established by this lane; counted as neither pass nor fail):**

- The git-derivation of the C² spec's "semantic blob `2869bae5…`" (§0.2). `NOT_OBSERVED`.
- Whether the owner has ever used a standalone ruling artifact anywhere outside this repository's
  tracked tree. Not searched outside the repository (out of scope). `NOT_OBSERVED`.
- Whether `od_1_reading` is intended to sit in `A16`'s **pre-build** or **post-build** portion. The
  design does not say (§5.3 `:474` names the fields but not the portion split beyond "result/delta").
  My analysis is deliberately robust to either reading: §1.4 shows the artifact is
  written-twice either way, and §8 closes the predicate on the *governor*, not on the portion.
  `NOT_OBSERVED`.
- Whether `a17_anchor_ref` (`:474`) was intended as a digest of A17's bytes. `NOT_OBSERVED`; the memo
  treats it as an unconsumed field and requires that it **not** be populated as a self-digest (§1.5).
- Whether V2, if implemented at Tier 1, would verify an owner-issued authorization rather than the
  presence of a self-authored `owner_authorization_ref` — the design specifies only the latter
  (`:1014`). This lane's §9 supplies the requirement; whether it is adopted is an owner decision.
  `NOT_OBSERVED` in the current design.
- Independent re-measurement of the design's empirical `codesign`/renderer digest pair, render
  determinism, and script-identity blobs. Out of this lane's authority and scope (no live probe, no
  host measurement). `NOT_OBSERVED` here; already reproduced by certification generation 1 per the
  design `:1258–1265`.
- Whether plan revision 9 received a formal owner *approval* as distinct from the implementation-scope
  *authorization*. The design says `NOT_OBSERVED` (`:1249–1253`); this lane confirms only the ledger
  text at `:339–341`. `NOT_OBSERVED`.

---

## 16. Verdict

**Verdict (one line):** MC-3 is confirmed as a **two-channel** producer election (authorship *and*
temporal), and the minimal non-weakening repair is to re-found the OD-1 branch selector as an
**owner-authored ruling artifact that is resolved from repository history at a commit prior to the
generation's pre-existing head `H`**, referenced from the already-anchored `A17` (not from the
twice-written `A16`), and applied by a verifier-side resolution predicate that makes B1 unavoidable
under OD-1(a) — a change that requires **an owner ruling plus a design revision only**, no C² spec
revision and no plan revision under OD-1(a).

**Explicit non-claims.** This memo takes **no** owner decision (no OD-1…OD-9 selection, and none of
`OPEN-B1`…`OPEN-B7`). It does not claim tamper-proofness for the ruling: spec §42 / design `R1` disclose
the limitation, and this lane **measured** that the repository cannot deliver owner-act attestation —
`commit.gpgsign=true` is configured yet every commit is unsigned (`%G?` = `N`), `gpg.ssh.allowedSignersFile`
is unconfigured so SSH signatures could not be verified anyway, and all actors share one git identity
(§6.2). The colluding-writer residual (`B-R4`) is therefore open and disclosed, and the mechanism's
honest claim is only *"unforgeable by generation B's own content, and detectable by an independent
reader"*. This lane performs no implementation, no spec/plan edit, no live probe, and no promotion.
