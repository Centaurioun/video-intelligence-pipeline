# Gate-3 Selected-Candidate — Remediation Generation 2 Ledger

**Run ID:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `gen2`
**Epoch:** Root Epoch 1, remediation generation 2 (fresh DeepSeek Harness instance)
**Status:** `GEN2_OPEN — RED VERIFICATION WAVE IN FLIGHT`
**Maturity:** `M1_CONTRACTED` (unchanged; ceiling `M3_SYNTHETIC_READY`)

> **Non-claim.** Static remediation only. `RT-01`–`RT-04` are **NOT** authorized and **NOT** executed.
> No protected/archive media, no real-media edit/export, no provider/cloud/model call or download,
> no Gate promotion, no maturity promotion, no canonical-`main` write, no destructive Git.

## 1. Recovered and independently verified starting state

All values below were re-derived from local Git and durable repository evidence before any action;
none were accepted from prose.

| Field | Verified value | How verified |
| --- | --- | --- |
| Selected integration worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected` | `git worktree list` |
| Branch | `experiment/gate3-selected-candidate-v1` | `git status --branch` |
| Branch HEAD at recovery | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` | `git rev-parse HEAD` |
| `PRODUCTION_CODE_SHA` | `32eb36438149ed307f8044425005838bf0c2c1f3` | `git rev-parse` (object present) |
| `CERTIFICATION_EVIDENCE_TIP` | `6a38c5522ccac6c385bbcd567aa08633c4d94f26` | `git rev-parse` |
| Docs-only relationship | `32eb364..6a38c55` touches **only** `docs/**`; `src`,`tests`,`schemas`,`scripts` subtree objects byte-identical | `git diff --name-only 32eb364 6a38c55 -- . ':(exclude)docs/'` empty; `git diff --stat -- src tests scripts schemas` empty |
| Candidate-A substrate | `b8af3378da7c9b84a07573f5c71ca03ae86f1087`, ancestor of `32eb364` | `git merge-base --is-ancestor` → YES |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (unchanged) | `git rev-parse 6a38c55:docs/architecture/CANONICAL_CONTRACTS.md` |
| Runtime evidence present? | **No** — no RT-01–RT-04 evidence in any Git history | `git log --all --name-only` filtered |
| Canonical `main` mutated by this execution? | **No** — `main = d7ad5a6`, `origin/main = bcdffb5`; the selected branch is a separate worktree | `git log main`, `git log origin/main` |
| Working-tree state at recovery | clean except **pre-existing untracked** `docs/gate3/**` runner output (6 files), preserved untouched | `git status --short` |
| Candidate-B namespace | absent from `src/`, `tests/`, `schemas/` | tree grep |

Baseline inventory at `6a38c55`: **65** test modules, **486** `def test_` methods.

## 2. Authority read before any production change

`AGENTS.md`; `src/gate3/AGENTS.md`; `tests/gate3/AGENTS.md`; `schemas/gate3/AGENTS.md`;
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`;
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`; the gen-1 freeze/handoff artifact;
`SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`;
`static-recertification-1/root/ROOT_ADJUDICATION.md`; the three sealed certifier memos and the
fresh re-certification evidence. No chat context was used.

## 3. Gen-2 bounded scope

BLOCKER-1…BLOCKER-9 **and** MAJOR-A…MAJOR-D, where the fresh-certification MAJORs map to the root
adjudication's substantiated non-blocking findings as:

| Gen-2 ID | Reported problem | Root adjudication source |
| --- | --- | --- |
| MAJOR-A | FR-09 empty/incomplete resource evidence | MAJOR-1 |
| MAJOR-B | FR-02/FR-10 bool/float stream seam | MAJOR-2 |
| MAJOR-C | FR-11 empty `source_revision_ids` | MAJOR-3 |
| MAJOR-D | FR-10/FR-15 `placements` type incoherence | MAJOR-4 |

Out of scope: latent string-only enum identity; absence-axis niceties already fail-closed; unrelated
optional-truthiness cleanup; machine-global lease architecture redesign; MINOR-only observations;
the downgraded FR-15 positive-receipt demonstration gap (DEMO-1).

## 4. Fresh dependency / collision map and RED wave

Base for every lane: `6a38c5522ccac6c385bbcd567aa08633c4d94f26`.
Lane worktrees: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/<lane>`.

| Lane | Branch | Scope | Exclusive new test file |
| --- | --- | --- | --- |
| R1 | `gen2/R1-source-temporal` | BLOCKER-1, BLOCKER-2, BLOCKER-3 | `tests/gate3/test_gen2_r1_source_temporal_authority.py` |
| R2 | `gen2/R2-evidence-qc` | BLOCKER-4 | `tests/gate3/test_gen2_r2_evidence_qc_identity.py` |
| R3 | `gen2/R3-receipt-run` | BLOCKER-5, BLOCKER-6, BLOCKER-7, MAJOR-A | `tests/gate3/test_gen2_r3_receipt_run_integrity.py` |
| R4 | `gen2/R4-tail-schema` | BLOCKER-8, MAJOR-D | `tests/gate3/test_gen2_r4_tail_schema_conformance.py` |
| R5 | `gen2/R5-relations` | BLOCKER-9 | `tests/gate3/test_gen2_r5_relation_mapping_authority.py` |
| R6 | `gen2/R6-planchain` | MAJOR-C | `tests/gate3/test_gen2_r6_plan_chain_provenance.py` |
| R7 | `gen2/R7-verify-integration` | integration seams, collision map | `tests/gate3/test_gen2_r7_integration_seams.py` |
| R8 | `gen2/R8-schema-conformance` | MAJOR-B (+ type-aware generalization) | `tests/gate3/test_gen2_r8_stream_index_type_authority.py` |

Each lane is write-restricted to its own test file plus its own memo
(`gen2/lanes/<lane>.md`), is forbidden from touching production code, schemas, scripts or existing
tests, and must produce a permanent regression that fails on this unfixed base for the intended
authority-derived reason, with explicit positive controls so no fix can be gamed by over-rejection.

## 5. Delegation-policy adjudication (recorded limitation, not a blocker)

Root `AGENTS.md` §21 sets a repository-wide default that every delegated child must be a
**verified effective** `gpt-5.6-luna` at `medium` reasoning, and that if effective model/reasoning
cannot be verified, the limitation/blocker must be recorded and the child must not be spawned.
§21 explicitly carves out direct user instruction as an override.

In this session the executing model is `deepseek-flash` and the harness exposes **no** per-spawn
model/reasoning override on the delegation surface, so effective child model/reasoning identity is
**not verifiable** from the root. The direct user instruction for this epoch, however, both names
the executor (`DEEPSEEK_HARNESS`) and **mandates** aggressive separate-context subagent delegation
for independent bounded work; it further requires the root to remain controller/scheduler/
integrator and to delegate substantial bounded work. Acting on that explicit instruction is the
§21-sanctioned override.

**Recorded limitation:** every lane memo carries `NOT_OBSERVED: effective child model/reasoning
identity`; the root records the same. This is a **process-metadata limitation only** — it does not
affect the technical correctness of any finding, each of which the root independently reproduces
from the exact base SHA before acceptance. No child was ever accepted on self-report. Should a
future epoch require strict §21 conformance, delegation under this harness must be re-authorized or
the harness must expose verifiable model identity.

## 6. Rolling frontier

### 6.1 RED wave — integrated additively

All eight RED lanes handed off and were re-executed by the root at the exact base SHA. Integration
is **additive only**: 8 new test modules + 8 lane memos, with **zero** non-`docs`/`tests` paths
changed. Recorded RED at base: R1 18/15, R2 14/9, R3 25/17, R4 17/6, R5 21/14, R6 18/7, R7 15/3,
R8 43/31.

RED-module SHA-256 baselines (used to prove no writer altered a RED assertion):

```
0f57140964ce81a4ef5bc4f96d1573bc443773827c12a5831789e8ec0334a1ac  test_gen2_r1_source_temporal_authority.py
571b070ea57a11b6c2b9f1b476af81381863941dd4c0c3c9e6cf6f3617d06852  test_gen2_r2_evidence_qc_identity.py
c21db85d9becf67b48c6db1190383fc811ec36d0c831ed6c4723c6c187b0de1b  test_gen2_r3_receipt_run_integrity.py
f7d264054c4f014ec3afa622d4e3804e7a84ab9aba2b9915ad34b59f6f8b6d0b  test_gen2_r4_tail_schema_conformance.py
499158c7546b1778d31545c352dc9dad353a64f5a06d1d1bf578457744bc7fb7  test_gen2_r5_relation_mapping_authority.py
5288d92b47c234f5e0392610ba03c87175f3f5fe4f0569e34ea353efc8f6c681  test_gen2_r6_plan_chain_provenance.py
43776d2b1083fe1f18eb759a3e1cba318f9d0c3ba2975f1741af782327d17e3f  test_gen2_r7_integration_seams.py
ed29f7f9cfa30aacada540d6071af9739412d426d900c46c25e20b446cf37c43  test_gen2_r8_stream_index_type_authority.py
```

### 6.2 Root adjudications issued during the RED wave

* **BLOCKER-1** — the certifier's literal claim ("inline `measurement_artifact` dict binds") is
  **REFUTED** by root reproduction: that form is structurally refused
  (`BINDING_ENTRY_NAMES_NO_PERSISTED_ARTIFACT_PATH`). The load-bearing defect is the
  **persisted-artifact path** seam, which the root reproduced (`"b"*64` binds with no file hashing to
  it). The permanent regression is anchored on the reproduced behaviour, not the refuted phrasing.
* **BLOCKER-8** — binding ruling `R-07.b` makes the **schema** the wrong side; the three tail fields
  are added properties-only, typed with no `enum`/`const` per `R-07.a`.
* **MAJOR-D** — **A.6 is correct** (`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:7957`,
  `placements: items: string`); no ruling authorizes changing it. The repair is producer + consumer,
  and `schemas/gate3/edit_plan_revision.json` is left byte-identical. Root initially leaned toward
  loosening the schema and corrected this against primary text.
* **MAJOR-C** — a `plan_scope == "REAL"`-conditioned reject is required: an unconditional one breaks
  three frozen synthetic tests (`test_plan.py:21`, `test_m3_end_to_end.py:14`,
  `test_fr15_full_chain.py::test_c2`).
* **BLOCKER-6/7 fixture tension** — the frozen fixtures that hand-write inventory-less /
  `attempt_id`-less manifests encode the closed defect. They are ROOT-RESERVED (ledger D2); writers
  must report and not edit them. The root re-authors them to the authoritative
  `runmanifest.build_run_manifest` shape **preserving every assertion**.
* **BLOCKER-5 residual** — `scripts/run-gate3-suite.sh` is ROOT-RESERVED-INTEGRATION (ledger D5), so a
  wholly fabricated but internally consistent manifest cannot be defeated inside `receipt.py` alone.
  This is recorded as a **characterised, not-closed** residual; no claim of closure is permitted.

### 6.3 MAJOR-D alias collision — ruled and steered

G-D raised a genuine authority collision: a `to_record()`-only placement-id projection breaks
root-reserved `tests/gate3/test_fr11_plan_chain.py:231`
(`record["placements"][0]["placement_id"] = "TAMPERED"` becomes a `str` index). Root verified that
`placement_interval` returns `None` for BOTH a bare id string AND the FR-11 minimal
`{"placement_id","track"}` dict — so FR-13 is already vacuous for that fixture and the alias
assertion does not depend on the interval shape. **Ruling:** implement the A.6 projection, keep
`self.placements` as the full records, keep `digest` over full state, and apply ONE authorized
root-reserved compatibility edit replacing that subTest with an emitted-list aliasing assertion
(unweakened, and strengthened to prove the emitted list is a copy). Steered into G-B, which owns
`plan.py`.

### 6.4 Writer-wave dispositions

| Lane | Scope | Memo/commit | Root disposition |
| --- | --- | --- | --- |
| G-D | BLOCKER-8 schema + MAJOR-D consumer | `gen2/G-D` @ `171d8fa` | **ACCEPTED-PENDING-INTEGRATION** — RED module byte-identical to baseline; schema delta exactly `R-07.b`; `edit_plan_revision.json` untouched; static checks `schemas,blob,properties` PASS; 0 pre-existing breakage |
| G-E | BLOCKER-9 relations | `gen2/G-E` @ `143c48b`/`f69c484` | **ACCEPTED-PENDING-INTEGRATION** — RED module byte-identical to baseline; predicate recomputes FR-04 status via `validate_hop` and requires domain connectivity, fully fail-closed; full suite 507 OK (skipped=1); 0 pre-existing breakage |

Sections 7+ are appended as the frontier advances.

## 8. Terminal settlement

**Root Epoch 1 terminal state: `STATIC_RE_CERTIFICATION_BLOCKED_AFTER_GEN2`.**

`GEN2_CANDIDATE_SHA = a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`.
Certifier B returned `CERT_B_VERDICT: BLOCKERS` (62 attacks: 11 EXPLOIT, 51 REJECTED).
The root independently reproduced three load-bearing defects at that exact SHA; the full
adjudication is `docs/gates/gate3/SELECTED_CANDIDATE_STATIC_RECERTIFICATION_2_OUTCOME.md`.

**No generation 3 was begun. No blocker was patched. Authority was not reinterpreted.**

Certifier A (`44e8daf6`, authority/spec) and Certifier C (`940dea4e`,
integration/completeness) were still running when the three blockers were root-confirmed.
Their verdicts are additive and cannot cure a substantiated load-bearing blocker; their
memos land under `.../gen2-certification-2/lane-A/**` and `lane-C/**` and a continuation
should integrate them with:

```
cd <selected-worktree>
git checkout gen2cert/A-authority-spec -- docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-A
git checkout gen2cert/C-integration-completeness -- docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-C
```

Sealed lanes preserved (docs-only tips vs the certified SHA): `gen2cert/A-authority-spec`,
`gen2cert/B-adversarial-falsegreen` (`1068c8903ecc46b58af80d682685ec2a5e749072`),
`gen2cert/C-integration-completeness`. Gen-2 writer lanes preserved under
`gen2/R1..R8` (RED) and `gen2/G-A..G-E` (GREEN), worktrees under
`/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/`.

## 9. Complete three-lane union

Certifier A `ACCEPTABLE` (291 probes, 291 PASS) · Certifier B `BLOCKERS` (62 attacks: 11 EXPLOIT,
51 REJECTED) · Certifier C `ACCEPTABLE` (7 probes; inventory 73 modules / 667 tests reconciled
exactly). All three tips are documentation-only vs `a4fb19f4…` (0 non-doc/test/schema/script paths).

Union adjudicated by evidence, not vote: **BLOCKED**. Three root-confirmed load-bearing blockers
(GEN2-BLK-1 fabricated MATCHED QC support; GEN2-BLK-2 T8 DTS evidence unenforced for `source_pts`;
GEN2-BLK-3 provenance-free bare-dict mapping licenses an FR-12 Match). Shared root cause: a
provenance-free caller-authored record is admitted because shape/internal consistency was validated
but artifact-borne provenance was not — the same class the root fixed in `render_adapter.py` during
this generation.

Additional union findings: MAJOR-A1 (shipped receipt CLI hardcodes its verifier attempt, so it can
never be claimable against the shipped runner's persisted manifest — root-confirmed by code fact,
fail-closed), MAJOR-A2 (admitted BLOCKER-5 residual, root-confirmed), F-C1 (`last_frame_extent` is
inert in `_tail_evidence_ok` — root-confirmed: dropping it or setting it to 12 still binds, while
dropping `extent_state` does not), MINOR-1/MINOR-3 (re-confirmed real, fail-safe, not load-bearing),
and a docs-only 183-vs-184 path count in the freeze artifact.

FR union board: **11/15 MET**; `NOT_MET` = FR-02, FR-12, FR-14 (load-bearing blockers) and FR-07
(two MAJOR caveats).

Full adjudication:
`docs/gates/gate3/SELECTED_CANDIDATE_STATIC_RECERTIFICATION_2_FINAL_UNION.md`.

**No generation 3 begun. No blocker patched. RT-01–RT-04 not run.**
