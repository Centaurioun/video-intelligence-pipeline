# Gate 3 ChatGPT Sandbox Candidate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Materialize the already-developed Gate-3 synthetic implementation as durable candidate code on an isolated experiment branch, apply the known proven residual repairs, freeze exact candidate SHAs, and hand the candidate to DeepSeek Harness for Mac-local runtime validation without touching the real Gate-3 controller branch.

**Architecture:** Reuse-first, not reimplementation-first. The existing approved Gate-3 design, 8,682-line implementation plan, disposable rehearsal evidence, B2 repair specification, and proven M-8 repair are source material. A branched ChatGPT conversation acts as the sole sandbox builder, the original Gate-3 coordinator acts as a read-only auditor, and DeepSeek Harness acts as the Mac-local runtime validator on frozen SHAs and separate validation/fix branches.

**Tech Stack:** Git/GitHub branch isolation; Python 3.14 standard library; `unittest`; Gate-3 pure-Python package; JSON schemas; shell wrappers; local FFmpeg/FFprobe 9.0.1 only during DeepSeek validation; no package installs or network/provider/model operations.

**Spec:** `docs/superpowers/specs/2026-09-14-gate3-chatgpt-sandbox-design.md`

## Global Constraints

- Experiment branch: `experiment/gate3-chatgpt-sandbox-v1`.
- Exact experiment base: `controller/gate3/portfolio-v1@50fa58344c77188cb240b77e49a7c974c6a5b2cc`.
- Do not write `controller/gate3/portfolio-v1`, canonical `main`, another Gate branch, or `docs/architecture/CANONICAL_CONTRACTS.md`.
- Gate-3 maturity remains `M1_CONTRACTED`; sandbox progress is not Gate promotion.
- Do not run or authorize protected/archive media, provider/cloud calls, model downloads, production export, or real-media editing.
- Reuse approved design/interfaces and previously materialized code where not superseded. Do not reopen T1–T11 or perform broad architecture research.
- Existing implementation plan is guidance; approved spec/owner rulings outrank it.
- ChatGPT and DeepSeek never co-write the same sandbox branch. Freeze an exact SHA before DeepSeek local validation.
- Heavy/local FFmpeg execution remains concurrency 1.
- No generated binary media, caches, secrets, credentials, or model weights may be committed.
- Known B2 and M-8 repairs must be incorporated before claiming their affected candidate surfaces are ready for local validation.
- Runtime-dependent claims require fresh DeepSeek-local evidence tied to the exact frozen candidate SHA.
- Default repair budget after first full local validation: at most two targeted repair generations.

---

## File structure for the experiment

### Experiment control artifacts

- `docs/experiments/gate3-chatgpt-sandbox/REUSE_MANIFEST.md` — one row per Gate-3 task 1–38, reusable/superseded/runtime state, source evidence, candidate commit.
- `docs/experiments/gate3-chatgpt-sandbox/PROGRESS.md` — append-only milestone ledger for sandbox candidate states.
- `docs/experiments/gate3-chatgpt-sandbox/AUDIT_HANDOFF.md` — frozen-SHA handoff envelope to the original coordinator.
- `docs/experiments/gate3-chatgpt-sandbox/RUNTIME_HANDOFF.md` — frozen-SHA handoff envelope to DeepSeek.
- `docs/experiments/gate3-chatgpt-sandbox/INTEGRATION_PACKAGE.md` — final experimental disposition, never an automatic Gate integration.

### Candidate implementation paths

Reuse the file map already frozen in:

`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`

The sandbox is expected to create the real candidate counterparts under:

- `src/gate3/`
- `tests/gate3/`
- `schemas/gate3/`
- `scripts/verify-gate3.py`
- `scripts/make-gate3-receipt.py`
- `scripts/run-gate3-suite.sh`
- `docs/gate3/` candidate evidence/receipt/run-manifest paths when needed by the existing plan

Do not duplicate the 8,682-line Gate-3 implementation plan inside this experiment plan. Use its exact Task 1–38 sections as source material, filtered through the reuse manifest and later repair evidence.

---

### Task 1: Establish the reuse manifest and sandbox ledger

**Files:**
- Create: `docs/experiments/gate3-chatgpt-sandbox/REUSE_MANIFEST.md`
- Create: `docs/experiments/gate3-chatgpt-sandbox/PROGRESS.md`

**Interfaces:**
- Consumes: current Gate-3 plan, system-rehearsal ledger, latest certification outcome, `B2_REPAIR_SPEC.md`, approved design, owner resolutions.
- Produces: authoritative experiment-only classification for every Task 1–38 and a durable execution ledger.

- [ ] **Step 1: Record exact authority snapshot**

`PROGRESS.md` must begin with:

```text
experiment_branch=experiment/gate3-chatgpt-sandbox-v1
experiment_base=50fa58344c77188cb240b77e49a7c974c6a5b2cc
controller_branch=controller/gate3/portfolio-v1
controller_base_observed=50fa58344c77188cb240b77e49a7c974c6a5b2cc
canonical_main_observed=d7ad5a66dec14524de330384fba981b90d62e069
authoritative_gate3_maturity=M1_CONTRACTED
sandbox_status=CANDIDATE_ONLY
```

- [ ] **Step 2: Build a 38-row reuse table**

Each Task 1–38 appears exactly once with columns:

```text
Task | Candidate paths | Prior evidence | Reuse state | Known repair | Runtime requirement | Candidate commit | Notes
```

`Reuse state` must be one of:

```text
REUSABLE_VERIFIED_REHEARSAL
REUSABLE_WITH_KNOWN_PATCH
SUPERSEDED
RUNTIME_REVALIDATION_REQUIRED
LOCAL_ONLY_PENDING
NOT_READY
```

- [ ] **Step 3: Apply mandatory initial classifications**

At minimum:

- B2-affected verifier/discriminating-VFR/receipt surfaces → `REUSABLE_WITH_KNOWN_PATCH` or `RUNTIME_REVALIDATION_REQUIRED`, never plain reusable.
- M-8 ingress surface → `REUSABLE_WITH_KNOWN_PATCH`.
- B1-closed tail path may be reusable only if the exact later B1-closing implementation is the source.
- Any task whose only prior evidence is prose review rather than materialized execution must say so.

- [ ] **Step 4: Static manifest self-check**

Verify manually/repository-side that task numbers `1` through `38` appear once each and no Task 39 exists.

- [ ] **Step 5: Commit**

Commit only the two experiment-control files.

Expected commit message:

```text
docs(gate3-sandbox): classify reusable Gate 3 work
```

---

### Task 2: Materialize Cluster A — temporal primitives and mappings

**Files:**
- Create/modify the candidate files corresponding to existing Gate-3 Tasks 1–12 under `src/gate3/` and `tests/gate3/`.

**Interfaces:**
- Consumes: normative T1–T11, existing Task 1–12 code/tests, later rehearsal corrections.
- Produces: exact rational/timebase, PTS, temporal, ordinal, timeline, and mapping candidate APIs used by later clusters.

- [ ] **Step 1: Read only the relevant source material**

Read the approved design sections for T1–T11, Task 1–12 sections of the existing Gate-3 plan, and any later finding that explicitly touches those tasks. Do not re-read unrelated broad review history.

- [ ] **Step 2: Materialize tests before or alongside each production file**

Create the exact Task 1–12 test modules specified by the existing plan. Preserve the intended RED behavior in history where practical; if ChatGPT cannot execute the repository locally, label test execution `RUNTIME_REVALIDATION_REQUIRED` rather than claiming RED/GREEN.

- [ ] **Step 3: Materialize production code from the latest non-superseded source**

Use the existing plan/rehearsal implementation rather than inventing new interfaces. Preserve:

- half-open boundaries;
- exact rational arithmetic;
- T3 start/end snapping;
- T7 measured-span-primary VFR logic;
- presentation-order source-frame semantics;
- T9 discontinuity rule;
- T10 mapping classification;
- T11 exact-rational timeline ticks.

- [ ] **Step 4: Exclude superseded forms**

Do not restore any historical caller-owned tail authority or other interface later removed by certified repair evidence.

- [ ] **Step 5: Static review**

Check imports, exact signatures, task-to-file ownership, and no dependencies on Gate 0/1/2 runtime modules.

- [ ] **Step 6: Update reuse manifest and commit**

Record candidate commit references for Tasks 1–12.

Expected commit message:

```text
feat(gate3-sandbox): materialize temporal core candidate
```

---

### Task 3: Materialize Cluster B — ingress, revision, refinement, and evidence

**Files:**
- Create/modify candidate counterparts for Tasks 13–19 under `src/gate3/` and `tests/gate3/`.

**Interfaces:**
- Consumes: Cluster A temporal primitives; Appendix A.1/A.3 semantics; existing Tasks 13–19.
- Produces: candidate-ingress, pre-revision, refinement request, relations, deterministic refinement, evidence, fixture-attestation APIs.

- [ ] **Step 1: Materialize the previously rehearsed baseline**

Use the latest non-superseded plan/rehearsal version for Tasks 13–19.

- [ ] **Step 2: Apply the dependency-safe M-8 fix while materializing `ingress.py`**

`reject_predicate` / related ingress checks must ensure:

```text
invocation_provenance is an object when present
invocation_provenance.method_kind ∈ deterministic|model_scored|human_judged
invocation_provenance.tool is a non-empty string
invocation_provenance.derivation is a non-empty string
invocation_provenance.config_digest is a non-empty string
start and end are integers
evidence_assertion_refs is a list of strings
provider_status is not null when present
top-level config_digest is a string when present
```

`config_digest=123` must become a controlled reject/downgrade path, never an uncaught `TypeError`.

- [ ] **Step 3: Add the exact M-8 regression cases to the relevant ingress tests**

Include the six reproduced negative mutations and one honest baseline that must remain admitted and A.1-valid once schema tests are available.

- [ ] **Step 4: Preserve the pre-revision projection ruling**

Do not add a thirteenth schema or new A.1 top-level fields. Supersession/pre-revision relationship stays on admitted evidence/provenance references as already ruled.

- [ ] **Step 5: Preserve deterministic-refinement binding rules**

Only Gate-3 deterministic source-native refinement may emit binding-eligible `source_pts`/`source_frame` records.

- [ ] **Step 6: Static review, manifest update, commit**

Expected commit message:

```text
feat(gate3-sandbox): materialize ingress refinement candidate
```

---

### Task 4: Materialize Cluster C — editorial, plan, placement, QC, and lease

**Files:**
- Create/modify candidate counterparts for Tasks 20–25 under `src/gate3/` and `tests/gate3/`.

**Interfaces:**
- Consumes: refined candidate ranges and evidence records.
- Produces: editorial decisions, presentation manifests, immutable edit-plan revisions, timeline placements, QC reports, resource-lease evidence.

- [ ] **Step 1: Materialize existing tested interfaces without feature expansion**

Keep playback speed `1.0`, hard cuts, no transitions/overlap, no audio requirement, no ASR/captions, no subject-aware crop, no production renderer choice.

- [ ] **Step 2: Preserve editorial authority separation**

Synthetic human principals may test structure but may not become real editorial authority, real `REVIEWED`, real technical/editorial `PASS`, or export authority.

- [ ] **Step 3: Preserve QC scope separation**

Technical and editorial QC remain separate; bare `PASS` is insufficient without the declared `qc_scope` and approved verifier/evidence chain.

- [ ] **Step 4: Materialize lease/resource logic**

Keep heavy-execution concurrency `1`, wall-clock ceiling `300 s`, transient media ceiling `256 MiB`, and resource breach as negative evidence.

- [ ] **Step 5: Static review, manifest update, commit**

Expected commit message:

```text
feat(gate3-sandbox): materialize editorial qc candidate
```

---

### Task 5: Materialize Cluster D — schemas, generator, catalog, contract guard

**Files:**
- Create/modify candidate counterparts for Tasks 26–29 under `schemas/gate3/`, `src/gate3/`, and `tests/gate3/`.
- Modify experiment-branch `.gitignore` only if required to satisfy the already specified media-ignore contract.

**Interfaces:**
- Consumes: Clusters A–C record shapes.
- Produces: 12 schemas, schema conformance tests, deterministic fixture recipes/generator/catalog, ownership/compatibility guard.

- [ ] **Step 1: Materialize exactly the approved 12 schemas**

Do not add a thirteenth Gate-3 schema.

- [ ] **Step 2: Encode producer/schema conformance tests**

At the Task-26 layer, where schemas legitimately exist, require representative outputs of producers to validate against their schemas.

For A.1, include the honest ingress baseline plus all six M-8 negative mutations so future producer/schema drift is executable evidence rather than prose.

- [ ] **Step 3: Materialize pure in-repo synthetic fixture generator and catalog**

Commit recipes/oracles only. Do not commit generated media binaries.

- [ ] **Step 4: Close the known `.gitignore` precondition**

Ensure the experiment branch contains the instruction/state needed for `media/probe.bin` to be ignored if the existing Task-29 guard expects it. Do not broaden ignore rules unnecessarily.

- [ ] **Step 5: Materialize contract-compatibility guard**

Use semantic/AST checks where the latest repaired plan does so; do not reintroduce text-grep false positives.

- [ ] **Step 6: Static review, manifest update, commit**

Expected commit message:

```text
feat(gate3-sandbox): materialize schemas fixtures candidate
```

---

### Task 6: Materialize Cluster E — M3 verifier, render, receipt, and suite candidate

**Files:**
- Create/modify candidate counterparts for Tasks 30–38 in `src/gate3/`, `tests/gate3/`, `scripts/`, and `docs/gate3/` paths declared by the existing plan.

**Interfaces:**
- Consumes: complete M2 candidate surface, real container paths during local validation.
- Produces: container measurement, verifier report, discriminating-VFR report, render round trip, receipt, run manifest, authoritative serial suite runner.

- [ ] **Step 1: Materialize Task 31 container-measurement dependency before verifier use**

Preserve the known `31 before 30` dependency where the verifier must re-derive from actual container bytes.

- [ ] **Step 2: Apply B2 as an executable repair, not a renamed authority channel**

`verify_discriminating_report` must:

```text
require both control_path and fixture_path
call classify_container(control_path)
call classify_container(fixture_path)
fail closed if either path is absent/unreadable
require recorded control.vfr == measured control.vfr
require recorded fixture.vfr == measured fixture.vfr
require measured control.vfr == false
require measured fixture.vfr == true
require source-byte digests to match remeasured bytes
recompute and require fixture_is_discriminating
```

The verifier may not accept caller-authored expected VFR strings as decisive evidence.

- [ ] **Step 3: Encode the exact B2 adversarial tests**

At minimum test these behaviors:

```text
A. honest control/fixture chain verifies
B. only vfr strings tampered while real digests remain untouched -> reject
C. expected classifications asserted over bytes that do not exhibit them -> reject
D. hand-written/invented digests -> reject
E. either container path absent -> reject
F. real vfr_nonuniform fixture satisfies fixture_is_discriminating
```

Do not substitute the weaker historical attack that merely changed fields away from expected constants.

- [ ] **Step 4: Close receipt/caller wiring**

`build_receipt` and `scripts/make-gate3-receipt.py` must require/pass both discriminating container paths. Eliminate section-2/runtime signature drift.

- [ ] **Step 5: Close measurement stream identity**

Receipt validation must reject a persisted measurement whose `stream_index` disagrees with the verifier/attestation measured stream.

- [ ] **Step 6: Correct Task-6 test placement if materialization would otherwise lose the two T7 deviation tests**

Ensure both tests are actual methods of the intended `TestVfr` class and are discovered by `unittest`.

- [ ] **Step 7: Ensure run manifest is a tracked deliverable**

The final staging/commit instructions include `docs/gate3/run-manifest.json` where the runtime produces it as a durable artifact.

- [ ] **Step 8: Materialize render/round-trip, receipt, and suite runner code without claiming it has run**

Anything requiring real generated container bytes or FFmpeg/ffprobe remains `RUNTIME_REVALIDATION_REQUIRED` until Task 9.

- [ ] **Step 9: Static review, manifest update, commit**

Expected commit message:

```text
feat(gate3-sandbox): materialize m3 verification candidate
```

---

### Task 7: ChatGPT-side closure audit and candidate freeze

**Files:**
- Create: `docs/experiments/gate3-chatgpt-sandbox/AUDIT_HANDOFF.md`
- Create: `docs/experiments/gate3-chatgpt-sandbox/RUNTIME_HANDOFF.md`
- Modify: `REUSE_MANIFEST.md`
- Modify: `PROGRESS.md`

**Interfaces:**
- Consumes: all Cluster A–E commits.
- Produces: one exact frozen ChatGPT candidate SHA and compact handoffs.

- [ ] **Step 1: Inventory changed paths**

Confirm every changed path is inside the experiment-authorized set and no Gate 0/1/2, canonical-contract, controller-state, or canonical-main file has been altered except experiment planning/control files and Gate-3 candidate paths explicitly required by the inherited plan.

- [ ] **Step 2: Perform static consistency checks**

Review:

- imports;
- signatures/call sites;
- declared vs implemented constants;
- all 38 test modules present as expected by the inherited plan;
- exactly 12 schemas;
- no stale removed interfaces;
- no generated binary media;
- no credentials/secrets;
- no maturity-promotion claim.

If execution is unavailable in the ChatGPT environment, say `NOT_OBSERVED` for runtime, never `PASS`.

- [ ] **Step 3: Run Six-Cycle self-critique**

Apply Cycles 1–6 from the design spec and record findings in `AUDIT_HANDOFF.md` with severity `BLOCKING`, `MATERIAL`, or `COMMENT`.

- [ ] **Step 4: Freeze**

Commit all current sandbox work. Record the exact SHA as:

```text
CHATGPT_SANDBOX_CANDIDATE_SHA=<exact sha>
```

After this point the Builder stops writing until Auditor and DeepSeek validation results are returned.

- [ ] **Step 5: Prepare runtime handoff**

`RUNTIME_HANDOFF.md` must tell DeepSeek exactly which frozen SHA to validate and list the required commands/probes, including the exact B2 adversarial cases and the full serial suite.

Expected commit message:

```text
docs(gate3-sandbox): freeze ChatGPT candidate for validation
```

---

### Task 8: Original coordinator performs independent read-only audit

**Files:**
- No sandbox code writes.
- Auditor may persist a separate audit memo only if the user explicitly asks for it; otherwise report in chat with exact repository evidence.

**Interfaces:**
- Consumes: frozen `CHATGPT_SANDBOX_CANDIDATE_SHA`, design spec, reuse manifest, inherited Gate-3 authority.
- Produces: `AUDIT_PASS_TO_RUNTIME`, `AUDIT_NEEDS_TARGETED_REPAIR`, or `AUDIT_REJECT`.

- [ ] **Step 1: Verify branch and frozen SHA independently from GitHub**

Do not trust the Builder's handoff alone.

- [ ] **Step 2: Re-run the Six-Cycle review as a critic**

Focus on authority drift, omitted later repairs, accidental stale plan code, caller-owned evidence channels, and overclaims.

- [ ] **Step 3: Compare reuse claims against the actual historical evidence**

Anything labeled reusable must have the evidence claimed in the manifest.

- [ ] **Step 4: Gate DeepSeek spend**

If static blockers are found, return them to the Builder before spending DeepSeek runtime tokens. If no static blocker remains, authorize moving the frozen SHA to local validation.

---

### Task 9: DeepSeek validates the frozen candidate on the user's Mac

**Files:**
- DeepSeek does not write `experiment/gate3-chatgpt-sandbox-v1`.
- If fixes are needed, create a separate branch/worktree based exactly on the frozen candidate, e.g. `experiment/gate3-deepseek-validation-v1`.

**Interfaces:**
- Consumes: frozen ChatGPT SHA, `RUNTIME_HANDOFF.md`.
- Produces: measured local validation report tied to exact SHA and optionally a separate repair candidate.

- [ ] **Step 1: Create isolated local worktree at the exact frozen candidate SHA**

Record:

```text
repo_root
worktree_path
branch/detached state
candidate_sha
python_version
ffmpeg_version
ffprobe_version
```

- [ ] **Step 2: Run targeted pure-Python tests first**

Start with the M-8/ingress, temporal, schema, verifier/receipt tests most likely to detect materialization drift before spending FFmpeg execution.

- [ ] **Step 3: Run the exact B2 adversarial probes**

The exact expected-over-wrong-bytes attack is mandatory. A weaker substitute is not certification evidence.

- [ ] **Step 4: Run synthetic container/measurement/render tests under one heavy lease**

Keep heavy concurrency exactly `1`.

- [ ] **Step 5: Run the authoritative full Gate-3 suite**

Use the candidate's `scripts/run-gate3-suite.sh` from repository root.

Measure and report:

```text
exit code
module/test counts
wall clock
peak generated/test media footprint
maximum heavy concurrency
persisted evidence paths/digests
```

- [ ] **Step 6: Run receipt production and fail-closed negatives**

Confirm honest chain and required negative cases from the inherited plan/repair spec.

- [ ] **Step 7: Produce a compact outcome**

One of:

```text
LOCAL_VALIDATION_GREEN
LOCAL_VALIDATION_TARGETED_REPAIR_REQUIRED
LOCAL_VALIDATION_BLOCKED_ENVIRONMENT
LOCAL_VALIDATION_REJECTED
```

Do not promote Gate maturity.

---

### Task 10: Targeted repair generation 1, only if Task 9 finds justified failures

**Files:**
- Repairs occur on a new candidate branch/commit sequence, not by rewriting frozen history.

**Interfaces:**
- Consumes: exact DeepSeek failure evidence.
- Produces: one targeted repaired candidate plus regression tests.

- [ ] **Step 1: Classify each failure**

```text
MATERIALIZATION_BUG
KNOWN_REPAIR_MISAPPLIED
LOCAL_ENVIRONMENT_ONLY
PLAN_SPEC_CONFLICT
NEW_IMPLEMENTATION_BUG
OUT_OF_SCOPE
```

- [ ] **Step 2: Choose the cheapest capable repair owner**

- Static/code-only and well-localized → return to ChatGPT Sandbox Builder.
- Requires local reproduction/FFmpeg/filesystem behavior → DeepSeek repair branch.
- Authority/spec conflict → stop and return to original Gate-3 coordinator; do not guess.

- [ ] **Step 3: Add/strengthen regression test before accepting repair**

Do not merely patch the symptom.

- [ ] **Step 4: Freeze repaired SHA and repeat Tasks 8–9 only for the affected scope plus the full final suite**

---

### Task 11: Targeted repair generation 2 — final default repair budget

**Files:**
- Same isolation rules as Task 10.

**Interfaces:**
- Consumes: residual load-bearing findings after generation 1.
- Produces: final default repaired candidate or terminal sandbox blocker.

- [ ] **Step 1: Repair only justified residual blockers**

Do not reopen broad discovery/research.

- [ ] **Step 2: Repeat exact affected regression tests and full suite**

- [ ] **Step 3: Trip the breaker if a load-bearing blocker remains**

Record:

```text
SANDBOX_NEEDS_WORK
```

with exact residual evidence. Do not begin a third repair generation without new explicit owner authorization.

---

### Task 12: Produce the experimental integration package

**Files:**
- Create: `docs/experiments/gate3-chatgpt-sandbox/INTEGRATION_PACKAGE.md`
- Modify: `PROGRESS.md`

**Interfaces:**
- Consumes: final frozen candidate, Auditor verdict, DeepSeek local evidence, repair history.
- Produces: one experiment disposition; no automatic merge.

- [ ] **Step 1: Record exact SHAs**

Include:

```text
experiment base
final ChatGPT candidate
DeepSeek validation base
any accepted repair commits
final validated candidate
```

- [ ] **Step 2: Record actual engineering progress separately from Gate maturity**

For each Task 1–38 report its highest evidence state:

```text
NOT_MATERIALIZED
MATERIALIZED
REVIEWED_STATICALLY
LOCAL_UNIT_GREEN
INTEGRATED_GREEN
ADVERSARIAL_GREEN
```

- [ ] **Step 3: Record non-claims**

At minimum:

```text
Gate-3 maturity remains M1_CONTRACTED unless separately promoted by owner action.
Protected-media editing/export NOT_OBSERVED and unauthorized.
Sandbox success is not canonical Gate-3 integration.
```

- [ ] **Step 4: Choose exactly one disposition**

```text
REJECT
PARTIAL_BACKPORT
CANDIDATE_FOR_GATE3_INTEGRATION_REVIEW
```

- [ ] **Step 5: Stop**

Do not merge or cherry-pick into the real Gate-3 controller from this plan. Integration is a new, separately authorized task.

---

## Six-Cycle plan refinement record

This execution plan was refined repeatedly before implementation rather than treating its first draft as final.

### Pass 1 — Reuse vs rewrite

**Initial risk:** an "independent ChatGPT implementation" would duplicate the existing Gate-3 R&D and waste the very investment this experiment is meant to preserve.

**Refinement:** every Task 1–38 must first receive a reuse classification. Existing non-superseded rehearsal code is the default source; fresh invention is exceptional.

### Pass 2 — Cost placement

**Initial risk:** DeepSeek could still be asked to re-review/rewrite the whole candidate, defeating the cost-saving goal.

**Refinement:** original coordinator performs the cheap static gate first; DeepSeek gets only a frozen candidate that has passed that gate and focuses on local/runtime work.

### Pass 3 — Writer provenance

**Initial risk:** ChatGPT and DeepSeek modifying the same experiment branch would blur ownership and make failures hard to attribute.

**Refinement:** strict write epochs and separate DeepSeek repair branch/worktree. Frozen SHAs are immutable handoff points.

### Pass 4 — Avoid all-or-nothing paralysis

**Initial risk:** one M3 bug could again prevent durable M2 progress.

**Refinement:** materialize and track Clusters A–D independently; Cluster-E blockers do not erase durable earlier candidate code. Gate maturity remains separate.

### Pass 5 — Adversarial quality

**Initial risk:** lowering DeepSeek usage could recreate false greens.

**Refinement:** the exact B2 defeating attack, honest chain, absent-path, invented-digest, stream-index, and full-suite checks are mandatory local probes. Weak substitutes do not count.

### Pass 6 — Convergence breaker

**Initial risk:** the sandbox could become another endless repair/certification loop.

**Refinement:** two targeted post-validation repair generations by default, then stop with evidence unless the owner explicitly authorizes more.

## Plan self-review

### Spec coverage

Covered: isolation, reuse-first execution, three-role separation, writer epochs, M2/M3 decomposition, known B2/M-8/material fixes, runtime handoff, Six-Cycle audit, bounded repair, integration package, non-promotion.

### Placeholder scan

No `TBD`, `TODO`, "implement later", or unconstrained generic repair step is intended as executable instruction. Runtime-only steps explicitly identify the DeepSeek/local owner and required evidence.

### Type/interface consistency

The plan intentionally does not invent replacement Gate-3 APIs. Exact production signatures remain sourced from the approved Gate-3 design and the latest non-superseded implementation-plan/repair artifacts. The B2 changes are stated as semantic requirements because the existing repair specification owns the exact interface correction.

### Scope check

This is one experiment: materialize an existing design on an isolated candidate branch and validate it. It does not include canonical Gate-3 integration, promotion, protected-media work, or a redesign of the Gate.
