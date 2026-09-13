# Gate-3 system-executable plan repair — WORK ORDER

**Run id:** `run-20260913-gate3-system-executable-plan-repair`
**Gate:** GATE 3 — EDITING / QC
**Status:** PREFLIGHT COMPLETE — repair and system rehearsal NOT YET STARTED
**Gate-3 maturity:** `M1_CONTRACTED` (unchanged; no promotion claimed or performed)

This file is a **durable work order**, written so a session with adequate context can execute the repair
without re-deriving anything. It exists because the previous two repair generations failed in the same way
and the fix is method, not effort.

---

## 0. Why this file exists instead of a partial repair

Both prior repair generations failed the same way: **the plan was validated as TEXT, not as a SYSTEM.**
Per-task counts, JSON/AST parses and a hand-picked module subset were treated as evidence of
executability. That method cannot detect:

- a changed signature whose production call site was not updated (the receipt script's
  `verifier_attestation=` kwarg — a regression created by the very repair that fixed that defect class);
- a runtime guard added by a repair contradicting another task's existing tests (Task 12 vs the MAT-10
  `producer_attempt_id` enforcement);
- a markdown fence broken by an edit's own splice (Task 15 L2122/L2287 — invisible to any text scan);
- a declared-but-never-written artifact (the run manifest only ever written into a deleted temp dir).

The controller therefore did **not** begin a third partial repair. The next session must execute the
rehearsal in section 5 BEFORE freezing anything.

---

## 1. Preflight result (COMPLETE — verified, not assumed)

| Check | Result |
| --- | --- |
| Branch / worktree | `controller/gate3/portfolio-v1` at `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` |
| local HEAD == remote | **YES** — `32c3f0b4f136e27117e174ad5baa57892b501ccc` |
| Expected starting HEAD | `32c3f0b4f136e27117e174ad5baa57892b501ccc` — matches |
| `1e61853f…` (failed frozen SHA) is an ancestor | **YES** |
| Current plan blob | `6391dcaea72a7cb6c6de41feb65ac3402ac31955` (identical to the failed frozen blob — the plan was never touched after the failed freeze) |
| `origin/main` | `d7ad5a66dec14524de330384fba981b90d62e069` (expected; `d7ad5a66` is a docs-only forward reconciliation of `b7ded2ee`, which remains an ancestor) |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — unchanged |
| Approved design blob `G3-DESIGN-v1` | `0e2a5a2b9669cd362360de7b936a458e214838fe` — unchanged |
| Architecture baseline | `36f5002028bd06481c184e64cbf318ceaa9bbfbc` exists |
| Prior ledgers | all three present (plan-certification, residual-plan-repair ledger + certification-outcome) |
| `src/gate3`, `tests/gate3`, `schemas/gate3` | all **absent** — no implementation exists |
| Concurrent writer | none; no lease lock; tree clean except untracked `.agents/` |

**Do not reset history.** The two failed certification cycles are durable evidence and must remain.

---

## 2. Authoritative defect source

`docs/agent-runs/run-20260913-gate3-residual-plan-repair/certification-outcome.md`

**Read the COMPLETE file including both appended lane reports** (lane B appendix and lane C appendix), not
just the union summary. The union as of the frozen blob `6391dcae…`:

- **6 VERIFIED BLOCKING** — NB-1/NB-2/NB-3/NB-4/NB-5/NB-6 as numbered in lane C, which map to
  BLK-A1…A4, BLK-B1.
- **20+ VERIFIED MATERIAL** — including lane B's M1–M7 and lane C's material list.
- **False-FIXED claims recorded against the previous repair's own ledger**: MAT-5 (shape half only),
  MAT-15, MAT-17 (partial), MAT-18, MAT-19, MAT-26 (partial), and §6 validation claims D/G/I.

---

## 3. The six blocking repairs (exact required outcomes)

| # | Defect | Required repair | Must NOT do |
| --- | --- | --- | --- |
| **BLK-1** | Task 12's four tests construct `MappingArtifact` without `producer_attempt_id`, which the MAT-10 repair made mandatory → `errors=4` | Supply `producer_attempt_id` in every Task-12 constructor and example | Do **not** weaken A.8 or drop the runtime requirement |
| **BLK-2** | A.13 `assertEqual(doc["required"], set(EXPECTED_REQUIRED[...]))` compares a JSON **list** to a **set** — can never pass (pre-existing; never previously reported) | Compare set to set (`set(doc["required"])`), and apply the same rule to every order-insensitive schema-required comparison in A.13 | Do not reorder the schema bodies to match the literal |
| **BLK-3** | The repair-added A.13 `MappingArtifact(...)` omits required `artifact_type`, `params`, `validated_sample`, `residual` → `TypeError`; and `to_record()["validated_sample"]` is a **tuple** where A.8 declares an **array** | Supply every required argument; emit a JSON-compatible **list** from every list-typed projection | Do not weaken A.8 |
| **BLK-4** | Task 33 parses generated container bytes **after** the `scratch_dir` context exits → `FileNotFoundError`; passes only when `GATE3_ARTIFACT_ROOT` happens to extend file lifetime | Move the parse **inside** the scratch context | Do not make correctness depend on the env var |
| **BLK-5** | Task 29's guard forbids raw substrings `"import gate0"`/`"from gate0"` in `src/gate3/*.py`, and Task 30's `verify.py` legitimately contains those strings in its own ownership check → the M3 runner exits 1 | Replace substring detection with an **AST-based import-semantic** check that rejects real `import gate0` / `from gate0 import …` (and Gate-1/2 equivalents) while allowing string literals that merely describe them | Do **not** obfuscate the source strings |
| **BLK-6** | `scripts/make-gate3-receipt.py` L5967 still passes the removed `verifier_attestation=` kwarg → `TypeError`; the real M3 receipt path is dead; §2 still advertises the old parameter | Rewrite the production call site to the current interface (`verifier_report`, `subject_ref`, `source_content_digest`) and align **§2 interface, Task 37 implementation, Task 37 tests, the script, Task 38's invocation, and all Appendix references** | Do not "fix" only the unit tests |

---

## 4. Material residuals in scope

Repair every verified material finding in the outcome. At minimum:

1. `§2 L163 DISCONTINUITY_GAP_MULTIPLE = 4` must agree with the calibrated implementation
   (`= 3`, Task 9) unless measured evidence requires otherwise. T7 non-uniformity and T9 discontinuity stay
   distinct.
2. `refine()` must enforce A.3's actual source-native **precision/domain** constraints; an A.3 record must
   not be binding-eligible while carrying a precision A.3 rejects (currently the 5-token Gate-3-local set
   admits `rendered-output`/`timeline-rational`/`semantic-window` on a `source_pts` record).
3. Ingress must enforce **every** A.1-required runtime envelope field for the relevant record
   (`origin_description`, `stream_index`, `evidence_assertion_refs`, `producer_attempt_id` are currently
   admitted when missing).
4. `ResolvedInterval.to_candidate_fields()` must produce an **A.1-admissible** representation. Do not emit
   top-level `supersedes`/`occurrence_ref`; carry the relationship through existing admissible
   evidence/provenance refs (`evidence_assertion_refs` where appropriate). **No thirteenth schema.**
5. The receipt must **open and validate** its referenced persisted verifier report and measurement/resource
   evidence. A path to a nonexistent file must not make M3 claimable. (Currently `build_receipt` gates on
   truthiness only and hashes the caller's in-memory dict.)
6. Tail binding must be tied to **measured/validated container facts plus derivation evidence**. A
   caller-manufactured tail-shaped dict must not create an arbitrary binding endpoint (currently
   `_tail_is_validated` is shape-only).
7. The authoritative resource path must consume **actual persisted lease/resource evidence**; do not
   hard-code `{"resource_failure": None}`.
8. The authoritative runner must **execute** the resource-budget validation path, not mention it only
   inside a `grep -v` exclusion expression.
9. `docs/gate3/run-manifest.json` and the required evidence outputs must be written to **durable
   repo-relative paths** during the real path — not only inside a deleted `TemporaryDirectory`.
10. Repair the six impossible `Expected: FAIL — FileNotFoundError: <module Step 1 just wrote>` RED lines
    (Tasks 29, 32, 33, 34, 36, 38); verification-only tasks must be labelled honestly.
11. Repair §1's file-map omissions (`schema_subset.py`, `runmanifest.py`) and the incorrect "39 modules"
    count; repair §6.2 M11 to list all three production deliverables.
12. Repair Appendix C's shared-file row (Task 8's `temporal.py` append; the phantom `pts.py` (3,9) pair),
    its producer→consumer lists (`refine → 22,23` false positives; `build_receipt` understated;
    `run_verification` and `tail_end` omitted), and the `classify_vfr` unpack-site count (actually 11).
13. Repair A.13's stale footer count (claims 16; the module has 17).
14. Repair §5 item 3's false `PtsTable` consumer entry for Task 8; §2's `PtsTable` contract omits
    `covering_tick`/`ordinal_of`.
15. Repair the **two malformed Markdown fences** in Task 15 (previously L2122, L2287) — a closing fence may
    never be glued to checklist/prose text.
16. Repair false-FIXED and stale references in Appendix C/D and §2. **Do not rewrite the historical
    ledgers** that record those false claims.

---

## 5. System rehearsal — MANDATORY BEFORE FREEZE

This is the primary change from both failed methods. A text scan is **not** evidence.

Create a **disposable** validation workspace **outside** the controller repository. From the **repaired
plan**, materialize and execute the Gate-3 system **in task order**, honouring each task's declared
`Files:`/Step semantics and shared-file modification semantics (notably `src/gate3/temporal.py`, created by
Task 4 and appended by Tasks 5–9) and the documented **Task 31 → Task 30** ordering override if it still
exists.

For each TDD implementation task:

1. materialize the Step-1 test state;
2. execute the documented **RED** command;
3. verify the observed failure is the **intended failure class**;
4. apply the Step-3 implementation;
5. execute the **GREEN** command;
6. require pass before proceeding.

For verification-only tasks: do **not** manufacture a RED; run the documented verification and require its
honest expected result.

After Task 29: run the **exact M2 exit command** and require all M2 modules green.

Then continue. At the final state:

- run **every** declared Gate-3 test module;
- run the **authoritative runner** (`scripts/run-gate3-suite.sh`) end to end;
- run the **REAL** `scripts/make-gate3-receipt.py`;
- run the **REAL** Gate-3 verifier wrapper where required;
- verify the persistent run manifest and evidence artifacts exist at their declared paths;
- validate generated records against A.1–A.12 where the plan declares producers;
- verify the resource evidence the receipt uses is the evidence the suite actually generated.

**No hand-written replacement values may stand in for failed system outputs.**

### Rehearsal acceptance conditions — do NOT freeze unless ALL hold

- every final Gate-3 test module passes;
- every task's documented GREEN is reachable;
- every verification-only task is honestly represented;
- the exact **M2 exit command** passes;
- the exact **authoritative M3 runner** exits 0;
- the exact **receipt production command** exits 0;
- the verifier report, container/measurement evidence and resource evidence the receipt references **exist
  on disk**;
- the run manifest exists at its declared persistent path;
- the receipt **cannot** become claimable when those files are deleted, corrupted, mismatched, or refer to
  another subject/source digest;
- Task 29's guard passes **after** `verify.py` exists;
- Task 33 passes both individually **and** inside the authoritative runner;
- A.13 passes as an **actual test module**;
- no malformed Markdown fences remain;
- no changed-signature stale call sites remain;
- canonical contract / spec / proposal remain unchanged.

If any fails: repair only while the defect is inside this bounded surface. If it reveals a genuinely new
architecture/spec decision, **STOP → `GOAL_NEEDS_ARCHITECTURE_REVIEW`**.

---

## 6. Owner rulings to honour during the repair

**Verifier authority model.** `is_verifier_produced` alone is **not** proof of historical authorship. Treat
shape/provenance validation and authoritative run linkage as **separate** concepts. A raw caller-supplied
attestation dict must not be sufficient for a real technical PASS or `m3_would_be_claimable`. The
authoritative chain is: actual source bytes → deterministic refinement → `run_verification` → persisted
verifier report → content/digest + subject + source identity checks → QC/receipt consumption. The
production receipt API must consume the persisted report/evidence path. A literal-only positive unit fixture
may test a low-level structural validator but must **not** demonstrate M3 claimability. Rename helpers whose
names overclaim authenticity. The honest scope is **structural/content-addressed provenance, not
cryptographic non-forgeability** — record that limitation rather than claiming forged files are impossible.

**Resolved pre-revision projection.** O-9 remains binding. `ResolvedInterval` may keep internal
`occurrence_ref`/`supersedes`, but its A.1 projection may contain **only** A.1-admissible top-level fields,
carrying the relationship through `evidence_assertion_refs` or equivalent existing refs. No unapproved
top-level A.1 fields; no thirteenth schema.

---

## 7. Changed-signature closure matrix (required before claiming completion)

For every interface altered, record definition, §2/interface declaration, all production call sites, all
tests, all scripts, all examples, all schema projections and all Appendix references. At minimum:
`build_receipt`, `MappingArtifact`/`MappingArtifact.to_record`, `DISCONTINUITY_GAP_MULTIPLE`,
`ResolvedInterval.to_candidate_fields`, the receipt evidence-loading helpers, the run-manifest producer, the
resource/lease evidence interface, and the Gate-ownership guard.

Search the **entire** plan for each changed symbol and each old parameter/field name. A signature change is
not complete until **0** stale production call sites, **0** stale test call sites, **0** stale interface
declarations and **0** contradictory current-state prose remain. Historical text explicitly labelled
historical/superseded may remain.

---

## 8. Markdown structural validation

Do not use grep counts as the only fence check. Run a **structural fenced-block parser** over the complete
repaired Markdown. Require: every opening fence closes; no closing fence glued to checklist/prose; every
complete Python block has a determinable role/path; every complete JSON block parses; labelled excerpts
remain explicitly labelled; no task's Step text is swallowed into a code fence. Persist the result.

---

## 9. Then, and only then

Commit the repaired plan and this run's ledger; push non-force; verify remote equality; record the exact
plan blob; freeze **`G3_SYSTEM_REPAIR_CERTIFICATION_SHA`**. Plan bytes must not change during
certification, and any ledger-only commit after the freeze must leave the plan blob identical.

Run **exactly three** independent read-only lanes against that same frozen SHA:

- **Lane A — system executability:** independently materialize the final plan into a fresh throwaway tree and
  run all final modules, the M2 exit, the authoritative runner and the receipt script. Must **not** rely on
  the controller's rehearsal report.
- **Lane B — contract/evidence adversarial:** A.1–A.12 producer/consumer agreement; C2 source-native
  restrictions; T1/T7/T9; tail evidence; subject/source-bound verifier evidence; persisted-report loading;
  receipt failure when evidence refs are absent/mismatched; resource evidence; run manifest;
  maturity/non-claims. Do not require cryptographic authenticity beyond the §6 owner ruling.
- **Lane C — residual + regression closure:** recheck every finding in the new residual matrix, specifically
  hunting stale call sites, constructor drift, list/tuple JSON drift, scratch-lifetime bugs, Markdown-fence
  corruption, stale interface constants, false module counts, declared-but-never-written artifacts and
  false FIXED claims.

**PASS requires 0 VERIFIED BLOCKING and 0 VERIFIED MATERIAL after controller adjudication.** Do not
vote-average. If a genuine defect survives: do not repair again in that task, do not launch another wave,
do not bind, do not start SDD — persist `PLAN_VERDICT = G3_PLAN_NEEDS_WORK` and stop for a human turn.

On PASS: bind the exact certified plan-bearing SHA as `G3_PLAN_EXECUTION_SHA` (distinct from any later
ledger-only closeout SHA), create a new implementation run ledger, and begin the already-authorized SDD
implementation without further human approval — one writer at a time, following the certified plan, not the
disposable rehearsal tree.

---

## 10. Standing prohibitions and maturity

Throughout repair, rehearsal, certification and implementation: maturity stays **`M1_CONTRACTED`**; M2/M3
outputs are **candidate evidence only**; no promotion without a later explicit human authorization; no
protected/archive media; no provider/cloud/model calls; no real-media editing/export; no canonical-contract
modification; no Gate-0/1/2 mutation; no canonical-main write; no destructive Git cleanup.

## 11. NOT_OBSERVED

- No repair has been applied at this revision; the plan blob is still `6391dcae…`, the failed frozen blob.
- No system rehearsal has been run.
- Effective child model/reasoning identity is not verifiable on this harness's subagent surface, and no
  repository-local default was discoverable.
- The previous repair's private validation scripts are not in the repository, so their "17/17 probes" claim
  cannot be re-observed — only contradicted, as the certification outcome does.
