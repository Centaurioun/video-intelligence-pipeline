# LANE-D — failure vocabulary, `N8` / Tier-1 gate, verification instruments, tier classification, target safety

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Lane:** `LANE-D-failure-vocabulary-n8-verification-target-safety`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo). No git write command. No build, sign,
codesign, `swift build`, live probe, network/provider call, model download, dependency install, or nested
delegation. No `PASS` is claimed for anything. No Tier-1 runtime test was executed in this turn.
**Scope:** the failure-code vocabulary, the `N8` / Tier-1 execution gate, verification instruments, tier
classification, and target safety — i.e. `P-MB-12`, `P-MB-13`, `P-MB-18`, FR3's `MB-4`/`MB-5` and FR4's
`B4`/`B5`.

---

## 0. Identity preflight, subject movement, and model verification

### 0.1 Declared subject (verified)

| Item | Command | Observed | Expected | Verdict |
|---|---|---|---|---|
| `git rev-parse HEAD` | — | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | same | **MATCH** |
| branch | `git rev-parse --abbrev-ref HEAD` | `controller/gate0/portfolio-v1` | same | **MATCH** |
| spec blob at `HEAD` | `git rev-parse HEAD:<spec>` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | same | **MATCH** |
| spec lines at `HEAD` | `git show HEAD:<spec> \| wc -l` | `774` | 774 | **MATCH** |
| spec sha256 at `HEAD` | — | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | same | **MATCH** |
| canonical `main` | — | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | same | **MATCH** (untouched) |

Revision-1 counts re-derived mechanically from the frozen bytes: nodes 14, stages 9, sub-stages 3,
predicates 19, failure codes 31 (31 rows, no duplicate token), invariants 11, verification checks 23 —
all agree with rev-1 §3.4.

### 0.2 `SUBJECT_MOVED` — the working tree was rewritten twice during this lane (MEASURED)

`git status --porcelain <spec>` returns ` M` and the file is **not** the declared subject. Timestamped
samples: `wc -l | git hash-object | shasum -a 256 (first 16)`.

| Sampled at | lines | blob | sha256 (16) | mtime |
|---|---|---|---|---|
| (first observation, this lane) | 774 | `33278b3b60f2a918cf8143a41503a16d08d0e675` | `ffdfd8539d4685b4` | — (HEAD state) |
| 15:44:41 | 1159 | `08fdcf80899af88e05ca1245a09551a06c6169f8` | `2e6d312531316fc4` | `Sep 20 15:44:41 2026` |
| 15:46:11 (stable over 3 samples / 8 s) | 1019 | `3b591855b77bffd184f6f0cf8e19050bdaeacc92` | `462faafc6ff5cdbe` | `Sep 20 15:46:11 2026` |
| 15:48 (third rewrite, observed after this memo was written) | 1006 | `767c97634bfdb248899de8792fd96d10c4c60fff` | — | — |

`HEAD`'s blob remained `33278b3b…` throughout. **An uncommitted, unattributed revision-2 candidate is
being written into the workspace by a concurrent writer while this wave runs — three distinct blobs were
observed inside roughly four minutes.** Consequence: no lane in
this wave can claim a frozen revision base at this time (AGENTS.md rule 39 requires one frozen SHA per
wave). This lane therefore anchors its normative tables on the **declared frozen subject** (`33278b3b…`,
774 lines) and treats revision-2 observations in §0.3 as **timestamped snapshots, not review findings**.
Sibling lanes `LANE-A`…`LANE-C`, `LANE-E` memos appeared in this lane's directory during the same window;
this lane wrote only its own file.

### 0.3 Revision-2 candidate snapshot (uncommitted, blob `3b591855…`, 1019 lines) — in-scope surfaces

| Surface | Revision-1 (frozen) | Revision-2 candidate (snapshot) |
|---|---|---|
| Failure codes | 31; §11.1 | **34**; §12.1 (`one semantic condition each`), with `Reachable because` and `Resulting branch` columns |
| `OWNER_RULING_NOT_PRIOR`, `OWNER_RULING_SCOPE_MISMATCH` | present | **removed with justification** (§12.1) |
| `BUILD_OUTPUT_SEAL_NOT_FROZEN` | absent | **present** |
| `OWNER_RULING_INAPPLICABLE`, `ANCHOR_DIGEST_NOT_RECORDED` | absent (uncoded conditions) | **present** |
| `SEAL_PROJECTION_ELISION_INVALID`, `SEAL_PROJECTION_PRIVACY_VIOLATION` | absent | **present** |
| `ABSENT` / `AMBIGUOUS` | `AMBIGUOUS` = "zero, **or** more than one" | `ABSENT` = zero admissible; `AMBIGUOUS` = more than one — **disjoint** |
| Predicates | 19 `MACHINE`/`MACHINE (Tier-1)` + 1 undefined third label | **27**, four-class vocabulary, all `MACHINE_*` |
| `N8` rows | 10, row #10 = "`OPEN-B2` decided by the owner" | **18**, owner-decision row **removed**; evaluator = verifier role; result = `S11.tier1_gate_state` + tracked-ledger pre-entry record; before entry, re-asserted before `N7` |
| Target safety | `TARGET_SAFETY_NOT_VALIDATED` orphan | resolved by **option (A)** — producer/predicate/vocabulary/home/lifecycle named (§13.4) |
| Verification checks | 23; declared 23 | **30**; declared 30 in the final snapshot (an intermediate snapshot declared 28) |
| Entitlement allowlist | `P16` cites an undeclared constant | §9.6 **declares** `PERMITTED_ENTITLEMENT_KEYS` / `PROHIBITED_ENTITLEMENT_KEYS` |

**§0.3 is not a review of revision 2.** It is recorded because the two count defects observed in the
intermediate snapshot (declared 9 stages vs 10 §4.1 rows; declared 28 checks vs 30 §14 rows) are exactly
the `MC-5`/`P-MB-18` class and must be re-checked by the coordinator against whatever revision is frozen.

### 0.4 Model / reasoning

Intended and required: provider `deepseek-official`, model `deepseek-flash`, reasoning `high`.
**Verified from supported runtime config**: `~/.dsh/settings.yaml` →
`agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`. No
`DSH_*` environment variable exposes model/reasoning in this session (`env | grep '^DSH_'` returns only
`DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`). Verdict: **not**
`MODEL_VERIFICATION_BLOCKED`; basis is the config file, which is the available supported metadata. No
`ESCALATION_REQUIRED` condition arose.

---

## 1. Measured capability inventory (each recorded as `MEASURED`)

| # | Capability | Exact command | Observed | Exists |
|---|---|---|---|---|
| M1 | `ENTITLEMENT_ALLOWLIST_VIOLATION` in production code | `grep -rn "ENTITLEMENT_ALLOWLIST_VIOLATION" --include=*.py .` | 0 matches | **NO** |
| M2 | `docs/gates/gate0/rulings/` | `ls -la docs/gates/gate0/rulings/` | `No such file or directory`; `docs/gates/gate0/` holds only `COORDINATOR_STATE.md` | **NO** |
| M3 | verifier measurement subject argument | `grep -n "add_argument" scripts/verify-stage-b-sandbox.py` | `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface` — **no app/bundle/digest argument** | **NO** |
| M4 | controller caller-supplied subject | `scripts/stage-b-signed-controller.py:544` | `add_argument("--app", required=True)` | **YES (the wrong surface)** |
| M5 | no-overwrite / exclusive create | `grep -rn "O_EXCL" --include=*.py --include=*.sh .` | 0 matches | **NO** |
| M6 | seal / CodeDirectory identity | `grep -rn "CDHash\|CodeDirectory" --include=*.py src/ scripts/` | 0 matches | **NO** |
| M7 | B1 constant in production code | `grep -rn "c6e5d058…a0e4" --include=*.py .` | only `tests/gate0/conftest.py:141`, `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:32`; **no production occurrence** | **NO** |
| M8 | reference/retention/package mechanics | `grep -rn "diff-filter\|ls-files --error-unmatch\|hash-object" --include=*.py --include=*.sh .` | 0 matches | **NO** |
| M9 | generation-identity collision | `grep -rn "GENERATION_IDENTITY_COLLISION" --include=*.py .` | 0 matches | **NO** |
| M10 | owner-ruling resolver | `grep -rn "OWNER_RULING_" --include=*.py .` | 0 matches | **NO** |
| M11 | v3 production certification walk | `grep -rn "derive_stage_b_v3_verdict" --include=*.py .` | definition only (`macos_stage_b_verdict.py:1558`); no production caller; `verify-stage-b-sandbox.py:453` returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED` | **NO** |
| M12 | frozen-`S1` passthrough | `scripts/stage-b-build-app.sh:11` | invokes `stage-b-discover-host.py` inline; `:12` renders from that fresh file — the build **re-runs discovery** | **NO** |
| M13 | operational `S8` (stdout-only extraction) | `scripts/stage-b-build-app.sh:21` | `codesign -dvvv --entitlements :- "$APP" > file 2>&1` — **stderr merged**, written to a file, not the `<?xml…</plist>`-slice-only definition | **NO** |
| M14 | signing-identity derived values | `scripts/stage-b-signed-controller.py:157–186` (`inspect_signature`) | reads human-readable `identity` and `designated_requirement`; **no derived-value/digest comparison** | **PARTIAL / wrong form** |
| M15 | renderer consumed field set | `scripts/stage-b-render-entitlements.py:13–20` | exactly the 8 `roots.*` keys, `tool_dependency_roots`, `python_dependency_roots`, and the `--output-root`-or-`roots.output` fallback; write root resolved by `exact()` | **YES (readable statically)** |
| M16 | target-safety producer + verifier derivation | `scripts/target-safety-validate.py`, `src/gate0/feasibility/macos_stage_b_target_safety.py` | `TARGET_SAFETY_ARTIFACT_SCHEMA`, `…_ROLE`, `…_CHECK_IDS` (8), `…_RULESET_VERSION=1`, `…_MAX_WINDOW_SECONDS=86400`, `derive_target_safety_state`, `validate_target_safety_artifact` all exist | **YES** |
| M17 | tracked target-safety artifact status | `git cat-file -p HEAD:docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json` | `schema_version = gate0.target-safety-validation-attempt.v1`; `configuration_binding.receipt_schema_version = stage-b-app-sandbox.v2`; `run_config_digest = null`; `entitlement_inventory_digest = null`; `C04_probe_call_site = NOT_OBSERVED (PROBE_CALL_SITE_NOT_PRESENT)`; `C07_entitlement_inventory = NOT_OBSERVED (SIGNED_BUNDLE_NOT_PRESENT)` | tracked, **v2-bound, cannot derive `VALIDATED`** |
| M18 | `derive_target_safety_state` signature/goal | `macos_stage_b_target_safety.py:398–461` | `(*, artifact, receipt_intent_label, run_config_digest, receipt_schema_version, now)` — **no inventory parameter**; the C07 binding is checked only for *being a digest* (`:445–447`), never for equality to a measured inventory | **the inventory arm does not exist** |
| M19 | C07 inventory consumer | `scripts/target-safety-validate.py:122–150` (`_entitlement_check(inventory_path)`) | caller-supplied path, consumed **while building the artifact offline** | producer-side only |
| M20 | personal-data scan instrument | `scripts/verify-workspace.sh:228–239` | credential patterns only (`AIza…`, `AKIA…`, `ghp_…`, `sk-…`, `-----BEGIN … PRIVATE KEY-----`); no email / common-name / personal-name pattern | **NO** |
| M21 | owner-ruling provenance in the repository | `grep -rn "GENERATION_SCOPED_ONLY" .` → 0; `docs/gates/gate0/COORDINATOR_STATE.md:102` | "owner decisions `OD-1`…`OD-9` remain undecided — none is taken, decided or pre-empted here" | **NOT RECORDED** |

---

## 2. Recommended failure-code table

Composition resulting from the mandated cleanup of the 31 rev-1 codes: **31 − 3 removed + 6 added = 34**
(identical cardinality and composition to the revision-2 snapshot; §12.1's own `Resulting branch` column
is replaced here by the mandated `CONSUMER_PREDICATE` column, which rev-2's table still lacks).

`EVALUATED_AT` uses the rev-2 stage/sub-stage identifiers for forward compatibility (`N4a`/`N4b`).

| CODE | ONE SEMANTIC CONDITION | EVALUATED_AT | REACHABLE_BECAUSE | CONSUMER_PREDICATE |
|---|---|---|---|---|
| `OWNER_RULING_ABSENT` | **exactly zero** admissible candidates for this generation | `N1`, `N5` | the authority path may hold no ruling, or none admitting this generation | `P1` (branch via `P2`) |
| `OWNER_RULING_AMBIGUOUS` | **more than one** admissible **distinct** candidate | `N1`, `N5` | two distinct `policy_decision_id` artifacts may both admit this generation | `P1` |
| `OWNER_RULING_UNRESOLVABLE` | a candidate's canonical artifact cannot be materialized, or one id carries divergent blobs | `N1`, `N5` | a non-resolving commit/path, a missing object, or divergent bytes are constructible | `P1` |
| `OWNER_RULING_DIGEST_MISMATCH` | resolved ruling bytes differ from the digest recorded in the ruling's own canonical block | `N1`, `N5` | a block may be edited after its digest was computed | `P1` |
| `OWNER_RULING_INAPPLICABLE` | the applicability/authority binding fails: `applicable_spec`/`applicable_plan` ≠ this generation's `S3` blobs, **or** `authority` is empty | `N1`, `N5` | a ruling may admit the generation identity yet name another spec/plan or carry no attribution | `P1` |
| `OWNER_RULING_NOT_EFFECTIVE` | `decision ≠ ALLOW`, **or** `expires_at` has lapsed at the evaluation instant, **or** `revocation_ref` resolves to an effective revocation | `N1`, `N5` | each of the three is constructible | `P3` |
| `OWNER_RULING_ALREADY_CONSUMED` | this `policy_decision_id` was consumed by a **different** committed generation | `N1`, `N6c`, `N7` | a prior committed generation may carry the same id | `P6` |
| `OWNER_RULING_BRANCH_CONFLICT` | the `S3` echo (reference tuple **and** resolved branch) differs from the verifier's independent resolution, **or** `P4` token coherence fails — **including a token outside a closed vocabulary** | `N1`, `N5` | a producer echo may disagree; a hand-authored token may be malformed | `P4` |
| `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` | a ruling in a descendant commit after `S0` supersedes the resolved one without accounting | `N5` | a later owner act is constructible | `P5` |
| `OWNER_RULING_SUPERSESSION_INCOMPLETE` | `OD-1(b)` selected but a required record element is missing, **or** `S6.supersedes` does not name the resolved id | `N6b` | an incomplete delta is constructible | `P19` |
| `GENERATION_IDENTITY_COLLISION` | the generation identity is reused | `N2` | an identity may be reused | `P7` |
| `RENDER_INPUT_NOT_FROZEN` | the render input is not the frozen `S1` | `N2`, `N4a`, `N5` | discovery may be re-run (M12) | `P8` |
| `OUTPUT_ROOT_AMBIGUOUS` | the effective write root has no unique recorded source, or disagrees with `S3` | `N2` | the renderer accepts both a CLI override and a discovery value (M15) | `P8` |
| `PREBUILD_ANCHOR_NOT_FROZEN` | `S7` was not created as specified, or an anchored digest re-read from it disagrees | `N3` | the commit may be absent or wrong | `P23` |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | an anchored path differs from its bytes in `S7` | `N5` | a build may write a tracked path | `P23` |
| `ANCHOR_DIGEST_NOT_RECORDED` | `S11` does not record each anchored input's digest | `N6a` | a recording step may be omitted | `P23` |
| `BUILD_OUTPUT_SEAL_NOT_FROZEN` | commit `B` was not created as specified, or a projection member re-read from it disagrees | `N4b` | the seal may be absent or divergent | `P10` |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | the scratch signing bytes differ from `S2`, or the sealed payload does not parse-equal the extraction | `N4a`, `N5` | a swapped render is constructible | `P9` |
| `SIGNING_IDENTITY_DRIFT` | the derived signing-identity values differ from the verifier's re-read of `B` | `N4a`, `N5` | a substituted identity is constructible | `P15` |
| `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | the measurement was not taken from commit `B` alone, or a caller/producer-authored path selected the subject | `N5` | a swapped bundle is constructible (M3, M4) | `P11` |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | a key in the verifier-derived extraction is outside the declared permitted set, or a declared prohibited key is present | `N5` | a widened entitlement set is constructible | `P14` |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | B1's byte-exact digest equality fails on the verifier-derived extraction | `N5` | a changed entitlement policy is constructible | `P12` |
| `BASELINE_ANCHOR_NOT_APPLIED` | `b1_mandatory` is true but `S11` records no applied B1 result | `N6a` | a recording omission is constructible | `P13` |
| `TARGET_SAFETY_NOT_VALIDATED` | the verifier-derived `target_safety_state` is not `VALIDATED` | `N5` | a stale/absent/unbound attempt is constructible (M17) | `P18` — **`REMOVE_RECOMMENDED` under resolution B (§7)** |
| `SEAL_PROJECTION_ELISION_INVALID` | a superblob member is neither retained nor elided-with-digest, or an elided member's digest does not equal its slot/derived binding | `N4b`, `N5` | a miscounted or mislabelled projection is constructible | `P16` |
| `SEAL_PROJECTION_PRIVACY_VIOLATION` | a retained projection member contains a forbidden personal-data field class | `N4b`, `N5` | a projection may include a personal value | `P17` |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | a re-render from `S1` is not byte-identical to `S2` | `N6b` | a non-deterministic renderer is constructible | `P20` |
| `REPRODUCIBILITY_PROOF_VACUOUS` | an effective-field perturbation did not diverge, or a non-effective one did | `N6b` | a vacuous proof is constructible | `P21` |
| `SUPERSESSION_DELTA_INVALID` | the verifier-computed delta is empty, incomplete, or does not resolve to `S6` | `N6b` | an empty delta is constructible | `P19` |
| `RESULT_MANIFEST_NOT_FINAL` | `S10` was not created last among result artifacts, or includes itself or `S13`'s commit SHA | `N6c` | a misordered manifest is constructible | `P22` |
| `EVIDENCE_PACKAGE_NOT_ADDITIVE` | `S13` modifies, deletes, renames or type-changes a path of `S7` or `S9` | `N7` | a non-additive diff is constructible | `P26` |
| `EVIDENCE_NOT_RETAINED` | a cited digest resolves to no retained home | `N7` | a scratch-only home is constructible | `P25` |
| `EVIDENCE_REFERENCE_UNRESOLVED` | a declared reference resolves to no declared resolution arm | `N7` | a dangling reference is constructible | `P24` |
| `GENERATION_B_TIER1_GATE_UNMET` | a §5 prerequisite row does not exist or does not verify | before entry, re-asserted before `N7` | the capabilities are absent at this base (`MEASURED`, §1) | `P27` |

### 2.1 Codes REMOVED from revision 1 (3) — with justification

| Code | Justification |
|---|---|
| `OWNER_RULING_NOT_PRIOR` | **Unreachable under the specified algorithm.** The candidate domain is enumerated from commits *strictly prior to `S0`*; a non-prior commit is not a candidate, so it can never produce this code. Zero admissible candidates is `OWNER_RULING_ABSENT`. A generation-authored echo naming a non-prior commit is `OWNER_RULING_BRANCH_CONFLICT`. Its single rev-1 occurrence was its own §11.1 row (MEASURED: `grep -c` = 1). |
| `OWNER_RULING_SCOPE_MISMATCH` | **Unreachable under the specified algorithm.** The scope filter is a *domain filter*, not a check: a candidate whose scope does not admit this generation is simply not admissible, which reduces the admissible count and resolves to `OWNER_RULING_ABSENT`. Under `GENERATION_SCOPED_ONLY` the `STANDING` arm does not exist at all. Its single rev-1 occurrence was its own §11.1 row (MEASURED: `grep -c` = 1). |
| `OWNER_RULING_NOT_PRIOR` / `SCOPE_MISMATCH` duplicate-ownership | **`OWNER_RULING_AMBIGUOUS` must not be defined as zero-or-many.** Rev-1 defined it as "zero, **or** more than one"; the same zero condition was owned by `OWNER_RULING_ABSENT`, so two codes owned one condition. Resolved by the disjoint redefinition above. |

### 2.2 Codes ADDED to revision 1 (6) — with justification

| Code | Justification |
|---|---|
| `BUILD_OUTPUT_SEAL_NOT_FROZEN` | Required by architecture A′: the build-output seal `B` is a new freeze boundary, and folding it into `PREBUILD_ANCHOR_NOT_FROZEN` would put two concepts under one code — the `N-12` class the "one identity concept, one code" discipline closes. |
| `OWNER_RULING_INAPPLICABLE` | The applicability/authority check of `P17`-equivalent was **uncoded** in rev-1 (FR3 `MB-4`, FR4 `B4`). Without it, `V-11` (predicate→code closure) is unsatisfiable. Reachable: a hand-authored ruling may name another spec/plan, or carry an empty `authority`. |
| `ANCHOR_DIGEST_NOT_RECORDED` | Rev-1 explicitly declined this code while `V-11` demanded zero gaps (FR4 `B4`). It owns a real recording-integrity condition and makes `V-11` satisfiable. Reachable: `S11` can omit an anchored digest. |
| `SEAL_PROJECTION_ELISION_INVALID` | A′ elides exactly two PII-bearing blobs; the elision must be provably of the *sealed* blob. Without a code the elision is unauditable. Reachable: the projection can be miscounted or mislabelled. |
| `SEAL_PROJECTION_PRIVACY_VIOLATION` | §10.4's non-discretionary privacy floor becomes a *machine* condition under A′; the personal-data scan of the retained projection needs its own fail-closed code. Reachable: a projection can include a personal value. |
| `BASELINE_ANCHOR_NOT_APPLIED` (**redesigned, not removed**) | Under the natural algorithm this code is a *meta-condition* ("required but not applied") and is unreachable. It becomes reachable only if `P13` makes an applied-B1 record a **recorded artifact obligation** of `S11`. Recommended treatment: **keep it with the `P13` predicate and the explicit `b1_mandatory` precondition**, which is what makes the condition constructible. Removing it is the smaller alternative if `P13` is not adopted. |

### 2.3 Closed-vocabulary condition — mapping, not a new code

`P1` requires `od_1_reading` (and, by `P4`, `baseline_policy`, `supersession_permitted`, `decision`,
`scope`) to lie in a closed vocabulary. Rev-1 left this uncoded. It maps to
`OWNER_RULING_BRANCH_CONFLICT` through `P4`'s token-coherence clause. **Smallest repair:** state in the
word-role table that an unknown token in any closed-vocabulary field is a `P4` coherence failure and
therefore `OWNER_RULING_BRANCH_CONFLICT`, so no reader must infer the mapping. No new code is required;
the alternative (`OWNER_RULING_VOCABULARY_INVALID`) is a defensible but larger change.

---

## 3. Predicate → code closure (both directions)

Both directions are **satisfiable** in the recommended composition. Rev-1's `V-11` was demonstrably
unsatisfiable (`P17` uncoded, `P19` explicitly declined); the revision-2 snapshot closes it by adding the
owning codes and the owning predicates (`P13`, `P20`–`P27`) that rev-1 lacked.

### 3.1 Predicate → reachable code or explicit deterministic result (27/27 closed)

| Predicate | Reachable code(s) / explicit deterministic result |
|---|---|
| `P1` candidate resolution | `OWNER_RULING_ABSENT`, `_AMBIGUOUS`, `_UNRESOLVABLE`, `_DIGEST_MISMATCH`, `_INAPPLICABLE` |
| `P2` fail-closed default | **explicit deterministic result**: `resolved_branch = OD1_RETAIN`, `b1_mandatory = true` |
| `P3` effectiveness | `OWNER_RULING_NOT_EFFECTIVE` |
| `P4` echo / token coherence | `OWNER_RULING_BRANCH_CONFLICT` |
| `P5` post-anchor amendment | `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` |
| `P6` one-shot consumption | `OWNER_RULING_ALREADY_CONSUMED` |
| `P7` generation identity | `GENERATION_IDENTITY_COLLISION` |
| `P8` capture-boundary coherence | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS` |
| `P9` sign-time byte binding | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| `P10` seal freeze | `BUILD_OUTPUT_SEAL_NOT_FROZEN` |
| `P11` verifier-derived measurement binding | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` |
| `P12` B1 byte-exact | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| `P13` baseline application completeness | `BASELINE_ANCHOR_NOT_APPLIED` |
| `P14` entitlement key closure | `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| `P15` signing-identity drift | `SIGNING_IDENTITY_DRIFT` |
| `P16` seal projection integrity | `SEAL_PROJECTION_ELISION_INVALID` |
| `P17` privacy projection scan | `SEAL_PROJECTION_PRIVACY_VIOLATION` |
| `P18` target-safety derivation | `TARGET_SAFETY_NOT_VALIDATED` |
| `P19` supersession delta and record | `SUPERSESSION_DELTA_INVALID`, `OWNER_RULING_SUPERSESSION_INCOMPLETE` |
| `P20` reproducibility byte equality | `RENDER_NOT_BYTE_REPRODUCIBLE` |
| `P21` reproducibility non-vacuity | `REPRODUCIBILITY_PROOF_VACUOUS` |
| `P22` result finalization order | `RESULT_MANIFEST_NOT_FINAL` |
| `P23` anchor byte equality and digest recording | `PREBUILD_ANCHOR_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ANCHOR_DIGEST_NOT_RECORDED` |
| `P24` reference closure | `EVIDENCE_REFERENCE_UNRESOLVED` |
| `P25` retention closure | `EVIDENCE_NOT_RETAINED` |
| `P26` additive package | `EVIDENCE_PACKAGE_NOT_ADDITIVE` |
| `P27` Tier-1 gate | `GENERATION_B_TIER1_GATE_UNMET` |

### 3.2 Code → predicate (34/34 owned; **0 orphans**)

Every row of §2 names a `CONSUMER_PREDICATE`; the inverse map is
`OWNER_RULING_*`→`P1`/`P3`/`P4`/`P5`/`P6`/`P19`; `GENERATION_IDENTITY_COLLISION`→`P7`;
`RENDER_INPUT_NOT_FROZEN`,`OUTPUT_ROOT_AMBIGUOUS`→`P8`; `SIGNING_ENTITLEMENTS_NOT_FROZEN`→`P9`;
`BUILD_OUTPUT_SEAL_NOT_FROZEN`→`P10`; `SIGNED_BYTES_NOT_VERIFIER_DERIVED`→`P11`;
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`→`P12`; `BASELINE_ANCHOR_NOT_APPLIED`→`P13`;
`ENTITLEMENT_ALLOWLIST_VIOLATION`→`P14`; `SIGNING_IDENTITY_DRIFT`→`P15`;
`SEAL_PROJECTION_ELISION_INVALID`→`P16`; `SEAL_PROJECTION_PRIVACY_VIOLATION`→`P17`;
`TARGET_SAFETY_NOT_VALIDATED`→`P18` (removed under B); `SUPERSESSION_DELTA_INVALID`→`P19`;
`RENDER_NOT_BYTE_REPRODUCIBLE`→`P20`; `REPRODUCIBILITY_PROOF_VACUOUS`→`P21`;
`RESULT_MANIFEST_NOT_FINAL`→`P22`;
`PREBUILD_ANCHOR_NOT_FROZEN`,`FROZEN_EVIDENCE_MUTATED_BY_BUILD`,`ANCHOR_DIGEST_NOT_RECORDED`→`P23`;
`EVIDENCE_REFERENCE_UNRESOLVED`→`P24`; `EVIDENCE_NOT_RETAINED`→`P25`;
`EVIDENCE_PACKAGE_NOT_ADDITIVE`→`P26`; `GENERATION_B_TIER1_GATE_UNMET`→`P27`.

**Rev-1 contrast (the defect this closes):** six rev-1 codes were owned by no §6 predicate —
`OUTPUT_ROOT_AMBIGUOUS`, `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS`,
`EVIDENCE_PACKAGE_NOT_ADDITIVE`, `EVIDENCE_NOT_RETAINED`, `GENERATION_B_TIER1_GATE_UNMET` — because rev-1's
`V-11` checked only predicate→code. Rev-1's `§12.1` also carried no `CONSUMER_PREDICATE` column at all.

---

## 4. Rewritten `N8` prerequisite table

Ordering, evaluator, and recording artifact (normative):

- **Who evaluates:** the **verifier role**, through its own named standalone entry point — never the
  producer's controller. Since commit identity does not separate the actors, the supportable claim is
  exactly `EXTERNAL_TO_GENERATION + INDEPENDENTLY_RE_RESOLVABLE`; `TAMPER_PROOF_OWNER_SIGNATURE` is never
  claimed.
- **What records the result:** the **tracked run ledger** records the **pre-entry** evaluation (per row:
  the command, the observed result, and the digest of each authority constant referenced); `S11`
  `VERIFICATION_RECORD` **echoes** the gate result and its evidence digests as `tier1_gate_state`.
  No node is added.
- **When:** evaluated **before entry** to the lifecycle (before `N0`) and **re-asserted before `N7`**
  (the packaging stage). Failure at either point ⇒ `GENERATION_B_TIER1_GATE_UNMET`, fail closed, no
  package.
- **No procedural Tier-0 path exists** (`OD-6`). `OPEN-B2` is **not** a prerequisite: under
  `GENERATION_SCOPED_ONLY`, `STANDING` is a *non-candidate* by construction, so the rev-1 row
  "`OPEN-B2` decided by the owner" is **deleted** and replaced by the scope-filter assertion inside row 2.

| # | PREREQUISITE | MACHINE CHECK | EXPECTED | EXISTS_TODAY |
|---|---|---|---|---|
| 1 | Frozen `S1` passthrough | build/sign invoked with the frozen snapshot; grep the build trace for a discovery invocation; force a re-render attempt | exit 0 with no discovery call; forced re-render exits non-zero | **NO** (M12) |
| 2 | Generation-scoped owner-ruling resolver | resolver over fixtures with 0, 1, 2 admissible **distinct** candidates, one divergent-blob candidate, one non-prior commit, one `STANDING`-scoped candidate | 0 ⇒ `OWNER_RULING_ABSENT`; 1 ⇒ resolved token; 2 ⇒ `OWNER_RULING_AMBIGUOUS`; divergent ⇒ `_UNRESOLVABLE`; non-prior ⇒ **not a candidate** ⇒ `ABSENT`; `STANDING` ⇒ **not a candidate** ⇒ `ABSENT` | **NO** (M2, M10) |
| 3 | No-ruling stronger-default behavior | pin a generation with no admissible ruling; assert no generation-authored field can select the weaker branch | `resolved_branch = OD1_RETAIN`, `b1_mandatory = true`, lifecycle **continues**, B1 evaluated | **NO** |
| 4 | Build-output `S9` seal | create `B` with `parent(B)=S7`; re-read every projection member from the object database | byte-equality for every member, else `BUILD_OUTPUT_SEAL_NOT_FROZEN` | **NO** (M6) |
| 5 | Verifier measurement from `S9`, **no caller-supplied subject** | run the verifier with a deliberately mismatched bundle; grep the CLI surface for a bundle/inventory subject argument | `SIGNED_BYTES_NOT_VERIFIER_DERIVED`; the subject argument is **absent** from the CLI (checkable diff) | **NO** (M3, M4 — the controller still requires `--app`) |
| 6 | Exact `S8` retention and B1 | pinned-input run; `sha256(S8)` where `S8` = stdout-only `<?xml…</plist>` slice + one trailing newline | equals the normative constant, else `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | **NO** (M7, M13) |
| 7 | Entitlement key closure | fixture with one permitted-set-violating key and one prohibited network key | `ENTITLEMENT_ALLOWLIST_VIOLATION` in both cases | **NO** (M1); the constant must be declared in the same revision |
| 8 | Reference resolution incl. commit-object identities | fixture with one reference of each declared class and one dangling reference | each resolves; dangling ⇒ `EVIDENCE_REFERENCE_UNRESOLVED` | **NO** (M8) |
| 9 | Generation identity separation | fixture reusing a committed generation identity | `GENERATION_IDENTITY_COLLISION` | **NO** (M9) |
| 10 | Package-retention checks | `git diff --diff-filter=MDRT --name-only` empty at both hops; retention resolution over the **staged** package comparing `git hash-object` to tree blob ids | empty diffs; every digest resolves, else `EVIDENCE_NOT_RETAINED` | **NO** (M8) |
| 11 | No-overwrite / exclusive-create | start twice against one capture/output destination | the second start fails closed rather than truncating | **NO** (M5) |
| 12 | Privacy projection construction | build the projection, commit it, re-read from the commit object | byte-identical; no CN, email, personal name, designated-requirement expression, or team identifier | **NO** (M20 for the scan) |
| 13 | Requirements/CMS elision validation | recompute the two elided-blob digests; compare to the CodeDirectory special slot and the recorded derived digest | equality, else `SEAL_PROJECTION_ELISION_INVALID` | **NO** (M6) |
| 14 | `S9` later-re-measurement checks | from `B`'s tree alone: member digests, CodeDirectory identity, code slots, special slots, `S8` re-derivation + B1 | every re-derivable member matches; **no `codesign` re-execution** | **NO** |
| 15 | Signing-identity derived-value check (**if retained as a predicate**) | fixture with a substituted derived value; assert no human-readable field participates | `SIGNING_IDENTITY_DRIFT` | **NO** (M14 — today only human-readable `identity`/`designated_requirement` are read) |
| 16 | ~~Target-safety producer/predicate~~ | **Deleted** with `TARGET_SAFETY_NOT_VALIDATED` under resolution **B** (§7). If the coordinator keeps resolution A, the smallest correct row is "`derive_target_safety_state` extended with a verifier-derived inventory parameter **and** an inventory-digest equality check; the attempt must be regenerated **after** `N4b`" — which adds a stage and is strictly larger than B | `target_safety_state = VALIDATED`, else `TARGET_SAFETY_NOT_VALIDATED` | **NO for the A form** (M18, M19, M17) |

**Coverage audit against rev-1's 10 rows:** rev-1 rows 2 (`P1`–`P5`, `P14`, `P15`, `P17`), 3, 6, 7
("retention"), 9, and 10 are retained/rewritten above; rev-1 row 4 (`P8`) is row 6 above; rev-1 rows 5 and
8 were `P9` and `P16`, both rewritten; rev-1 row 10 is **deleted** (false prerequisite). Rows **1, 8, 9,
11, 12, 14, 15** are **new**, covering rev-1's unguarded Tier-1 predicates `P5`, `P6`, `P9`, `P19`, `P21`,
`P22`, `P23`, `P26` and the A′ capabilities. **A row exists for every `MACHINE_REQUIRES_TIER1` predicate**
constraint that this lane can verify; see finding `F-3` for the revision-2 shortfall.

---

## 5. Tier-class definitions and per-capability tier table

### 5.1 Closed tier vocabulary (4 values; no other label is admissible)

| Class | Precise definition |
|---|---|
| `MACHINE_AVAILABLE_NOW` | The deterministic check **and every tool and input it needs** exist in the repository **at this base**. The check is executable today by an operator over tracked bytes with no new code: `git cat-file`, `git diff`, `git ls-files`, `git hash-object`, `shasum`/`sha256sum`, `grep`, and the unchanged tracked scripts. **A check whose required artifact type, producer, resolver, or scan does not exist at this base is not in this class.** |
| `MACHINE_REQUIRES_TIER1` | The check is deterministic in form and specified precisely enough to implement, but **at least one required component does not exist at this base**; it becomes fireable only in the prerequisite phase. **Such a check must never be described as enforced, and must never be labelled `MACHINE_AVAILABLE_NOW` on the strength of its tools alone.** |
| `DOCUMENT_CHECK` | Checkable against **this specification's own text** by static inspection: counts, closure tables, vocabulary closure, key uniqueness, placeholder absence, method-vs-expected consistency. No repository runtime state is involved. |
| `NOT_OBSERVED` | An **availability/status** condition: the subject or instance does not exist at this base, so no check can be evaluated and no `PASS`/`FAIL` is recorded. It is not an evidence class (AGENTS.md rule 6). |

### 5.2 Per-capability tier table (the `N8` capabilities)

| # | Capability | Class | `EXISTS_TODAY` evidence |
|---|---|---|---|
| C1 | Frozen `S1` passthrough | `MACHINE_REQUIRES_TIER1` | M12 |
| C2 | Generation-scoped owner-ruling resolver | `MACHINE_REQUIRES_TIER1` | M2, M10 |
| C3 | No-ruling stronger-default behavior | `MACHINE_REQUIRES_TIER1` | no implementation exists |
| C4 | Build-output `S9` seal | `MACHINE_REQUIRES_TIER1` | M6 |
| C5 | Verifier measurement from `S9`, no caller-supplied subject | `MACHINE_REQUIRES_TIER1` | M3, M4 |
| C6 | Exact `S8` retention + B1 | `MACHINE_REQUIRES_TIER1` | M7, M13 |
| C7 | Entitlement key closure | `MACHINE_REQUIRES_TIER1` | M1 |
| C8 | Reference resolution incl. commit-object identities | `MACHINE_REQUIRES_TIER1` | M8 |
| C9 | Generation identity separation | `MACHINE_REQUIRES_TIER1` | M9 |
| C10 | Package-retention checks | `MACHINE_REQUIRES_TIER1` | M8 |
| C11 | No-overwrite / exclusive create | `MACHINE_REQUIRES_TIER1` | M5 |
| C12 | Privacy projection construction | `MACHINE_REQUIRES_TIER1` | no construction code; M20 for the scan |
| C13 | Requirements/CMS elision validation | `MACHINE_REQUIRES_TIER1` | M6 |
| C14 | `S9` later-re-measurement checks | `MACHINE_REQUIRES_TIER1` | no re-measurement code |
| C15 | Signing-identity derived-value check | `MACHINE_REQUIRES_TIER1` | M14 |
| C16 | Target-safety producer/predicate | **`NOT_OBSERVED` for Generation B under resolution B**; the C² surface is `MACHINE_AVAILABLE_NOW` but no tracked artifact derives `VALIDATED` | M16, M17, M18, M19 |
| C17 | Renderer consumed field set (static read) | `MACHINE_AVAILABLE_NOW` | M15 |
| C18 | Byte/digest/commit comparisons (`git cat-file`/`hash-object`/`diff`/`ls-files`, `shasum`) | `MACHINE_AVAILABLE_NOW` | tools present; `which git shasum` succeed |
| C19 | Central verifier measurement surface | `MACHINE_REQUIRES_TIER1` | M11 |

**Consequence.** No capability in the `N8` set is genuinely `MACHINE_AVAILABLE_NOW`; only the static
grep/read checks (C17, C18) are. Any table that labels a generation-artifact-dependent check
`MACHINE_AVAILABLE_NOW` is a false-enforcement claim of the `MB-4` class.

---

## 6. Target-safety resolution

### 6.1 Recommendation: **option (B)** — remove the orphan code and defer to the governing contract

**Exact normative text (ready to merge, replacing the rev-1 §11.1 row, the rev-1 §4.1 `N5` cell entry,
and any target-safety predicate/row):**

> **Target safety is not a predicate of this evidence graph.** The Generation-B lifecycle defined by this
> specification (§4) performs capture, render, anchor, build/sign, seal, measurement, attestation, and
> packaging. **It contains no launch, no probe, no execution, and no network or host contact**, so no
> target-safety condition is created or observable at any stage of it. `TARGET_SAFETY_NOT_VALIDATED` is
> therefore **removed** from the failure vocabulary, and no target-safety producer, predicate, node,
> reference arm, or prerequisite row is added.
>
> Target safety remains governed exclusively by the existing contract:
> `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` revision 6
> (blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`) §11.5 and predicate **C15**, which derive
> `target_safety_state ∈ {VALIDATED, STALE, NOT_OBSERVED}` from a producer-supplied
> `target_safety_validation_ref`, and by the tracked validation artifacts under `docs/gate0/target-safety/`
> produced by `scripts/target-safety-validate.py` and consumed by
> `src/gate0/feasibility/macos_stage_b_target_safety.py`. **This specification neither duplicates,
> relaxes, nor replaces C15.**
>
> **Re-entry trigger (normative).** If a future revision of this specification adds any stage or
> sub-stage that launches, executes, repeats, or otherwise causes the built application to run, C15
> becomes a mandatory pre-condition of that stage and a target-safety failure code **must** be
> re-introduced in that same revision, with a verifier-derived state, a recorded result home, and a
> reachability argument. Until then, no target-safety code may appear anywhere in this specification.

### 6.2 Why not option (A), with full justification

Option (A) is *structurally* definable and the revision-2 snapshot defined it competently as a
*definition* (§13.4: existing producer, existing derivation, C² vocabulary, reference home, result home,
fail-closed stage). It fails on the **lifecycle** requirement, on measured code facts:

1. **The named predicate does not consume an inventory, and never compares one.** `MEASURED`:
   `derive_target_safety_state(*, artifact, receipt_intent_label, run_config_digest,
   receipt_schema_version, now)` has **no inventory parameter**
   (`macos_stage_b_target_safety.py:398–401`), and its only C07 handling is
   `if statuses["C07_entitlement_inventory"] == "PASS" and not _is_digest(binding["entitlement_inventory_digest"]): return "NOT_OBSERVED"`
   (`:445–447`) — it checks that the binding value **is a digest**, never that it equals the measured
   seal inventory. The A-form claim "the verifier … re-checks the inventory digest binding" against the
   seal is **not implemented and not implementable by the named predicate**.
2. **The C07 input cannot precede the artifact that must carry it.** `MEASURED`: the inventory is
   consumed by `_entitlement_check(inventory_path)` inside `scripts/target-safety-validate.py:122–150`,
   which runs **while the producer builds the attempt artifact offline**. Option (A)'s lifecycle places
   that build **before the generation**, while the only verifier-derived inventory comes from the seal
   `B`, created at `N4b` **during** the generation. A seal-derived inventory therefore cannot enter the
   C07 status of the same generation's attempt. This is a **temporal impossibility**, not a wording
   defect; the same generation can never produce both.
3. **`VALIDATED` is consequently unreachable, so the requirement is a false prerequisite.** `MEASURED`:
   the one tracked `…-attempt.json` is v2-bound (`configuration_binding.receipt_schema_version =
   stage-b-app-sandbox.v2`, `run_config_digest = null`, `entitlement_inventory_digest = null`) and its
   `C04_probe_call_site` and `C07_entitlement_inventory` are both `NOT_OBSERVED`; C² rev-6 §41 requires a
   **v3-bound** regeneration. A state other than `VALIDATED` ⇒ `TARGET_SAFETY_NOT_VALIDATED` ⇒ Generation
   B blocked. Option (A) as written therefore blocks Generation B permanently through a row that cannot
   be satisfied in the same generation — precisely the "false prerequisite" class the removal of the
   `OPEN-B2` row was meant to eliminate.
4. **Scope.** The Generation-B lifecycle never launches the application, so C15's subject (the synthetic
   probe's target) has no referent in this graph. Importing a C² Stage-B run predicate into a
   build/sign lifecycle is a scope error, not a strengthening.
5. **Cost.** Option (B) is 0 nodes, 0 predicates, 0 stages, −1 failure code. The smallest *correct*
   option (A) requires (α) extending the derivation with an inventory parameter and an equality check and
   (β) moving the attempt's creation after `N4b` — a new stage/sub-stage and a pre-build/post-build
   re-ordering — i.e. strictly larger, and it duplicates C15.

**Classification of the residual risk under (B):** none to the Generation-B graph (no target contact);
the live target-safety obligation remains exactly C²'s, with its own fail-closed `NOT_OBSERVED` behavior
already implemented and disclosed. Under (B) the honest statement required by §12.4/§13.5 is unchanged.

---

## 7. Verification-instrument table

`ID | METHOD | EXPECTED | INSTRUMENT | CLASS`. `+` marks checks this lane adds; the rest correspond to
rev-2's `V-n` numbering, with the corrections named in §8. Every row is either objectively executable
against the current specification text **or** labelled as requiring Tier-1; none may pass while its own
invariant is falsified.

| ID | METHOD | EXPECTED | INSTRUMENT | CLASS |
|---|---|---|---|---|
| V-1 | Count `S0`…`S13` rows in §3.1 | 14 | read + `grep -cE '^\| `S[0-9]+` \|'` on §3.1 | `DOCUMENT_CHECK` |
| V-2 | Count `N0`…`N8` rows in §4.1 | 9 | `grep -cE '^\| \*\*N[0-9]'` on §4.1 **only** (sub-stage rows excluded) | `DOCUMENT_CHECK` |
| V-3 | Count §4.2 rows; require every §4.2 identifier to be absent from §4.1's `Stage` column | 5 sub-stages; zero identifier collisions between §4.1 and §4.2 | `grep`/`comm` over the two tables | `DOCUMENT_CHECK` |
| V-4 | Count distinct ranks in §4.3 | 10 | read §4.3 | `DOCUMENT_CHECK` |
| V-5 | Always-present nodes = total − conditional (`S5`, `S6`) | 12 | read §3.2 | `DOCUMENT_CHECK` |
| V-6 | **Edge-table rank validation**: for every edge row require `CONSUMER_RANK > CONSUMED_RANK`; require the row count to equal the declared count | 38 rows, zero violations | §4.4 table bytes; `awk -F'\|'` numeric comparison | `DOCUMENT_CHECK` |
| V-7 | No self edge (`CONSUMER == CONSUMED`), no future edge (`CONSUMER_RANK <= CONSUMED_RANK`) | zero | §4.4 table bytes | `DOCUMENT_CHECK` |
| V-8 | Non-edge completeness: every unordered pair sharing a rank appears in §4.6 | 7 rows, complete | rank map (§4.3) × §4.6 table | `DOCUMENT_CHECK` |
| V-9 | Count §6.2 rows | 27 | `grep -cE '^\| \*\*P[0-9]+\*\*'` on §6.2 | `DOCUMENT_CHECK` |
| V-10 | Count §12.1 rows **by row**, not by token shape | 34 | `awk` over §12.1's row range | `DOCUMENT_CHECK` |
| V-11 | **Predicate→result closure**: every §6.2 row names ≥1 §12.1 code or an explicit deterministic result | zero gaps | §6.2 ∪ §12.1 token sets; `comm -23` | `DOCUMENT_CHECK` |
| V-12 | **Code→predicate closure**: every §12.1 `CONSUMER_PREDICATE` cell is non-empty and names a §6.2 predicate (requires adding the column — §8 F-7) | zero orphans | §12.1 × §6.2 token sets | `DOCUMENT_CHECK` |
| V-13 | Reachability audit: every §12.1 row has a non-empty `Reachable because` cell | zero empty | §12.1 bytes | `DOCUMENT_CHECK` |
| V-14 | Creator/owner/consumer closure: every §3.1 row has exactly one creating stage, one owner, and ≥1 **named** consumer that is a predicate, a governed boundary check, or a declared resolution arm | zero gaps; `S13`'s consumer must be a predicate/arm, not prose | §3.1 table + §6.2/§8.4 vocabularies | `DOCUMENT_CHECK` |
| V-15 | Normative-field consumer closure: every required field names a predicate that exists in §6.2 | zero unconsumed | §9.2 table × §6.2 | `DOCUMENT_CHECK` |
| V-16 | `S7`→`S9`→`S13` topology: `parent(S9)=S7`, `parent(S13)=S9`, and `git diff --diff-filter=MDRT --name-only` empty at both hops | empty for both hops | `git rev-list --parents`, `git diff` | `MACHINE_AVAILABLE_NOW` |
| V-17 | Commit-object resolution model: all reference classes and the commit-object arm are declared, and no rule resolves a commit SHA as a file path | present | §8.4/§8.5 bytes + `grep -n 'ls-files'` | `DOCUMENT_CHECK` |
| V-18 | `S8`/`S9` binding: commit `B` is the only measurement subject and no caller/producer path appears | present | §4.4 edges + §7 text + `grep -n 'add_argument' scripts/verify-stage-b-sandbox.py` (M3) | `DOCUMENT_CHECK` |
| V-19 | Retention closure arms exist and commit identities are exempt from path resolution | present | §8.5 bytes | `DOCUMENT_CHECK` |
| V-20 | **No raw-discovery evidence in tracked surfaces**: scan every tracked artifact **including the run ledger** for raw-discovery bytes, digests, or fingerprints | zero | `git grep` over tracked paths for the discovery filename and any 64-hex digest not attributable to a declared artifact | `MACHINE_AVAILABLE_NOW` |
| V-21 | **No forbidden personal-data field class** in tracked new evidence | zero | **requires a declared scan** (email/CN/personal-name/team-identifier/designated-requirement-expression classes + `STANDING` token). The implemented scan (M20) cannot detect these ⇒ the full check is `MACHINE_REQUIRES_TIER1`; a `DOCUMENT_CHECK` is available only for **this document's own text** | `MACHINE_REQUIRES_TIER1` (+ `DOCUMENT_CHECK` for the spec text) |
| V-22 | Ruling candidate uniqueness semantics: candidate identity, dedup key, canonical commit, divergent-blob handling, and exactly-one-admissible precedence are stated; `ABSENT` ⇔ zero and `AMBIGUOUS` ⇔ ≥2 are **disjoint** | present; disjoint | §9.3 + §12.1 `ABSENT`/`AMBIGUOUS` rows | `DOCUMENT_CHECK` |
| V-23 | No-ruling default semantics: the default is representable (nullable owner node, lifecycle continues, B1 mandatory, echo token defined) | present | §9.4 + §12.1 `OWNER_RULING_ABSENT` row + `N1` cell | `DOCUMENT_CHECK` |
| V-24 | **Tier-classification honesty, both directions**: four classes defined, **and** for every `MACHINE_AVAILABLE_NOW` predicate every component it requires has `Exists today ∈ {YES, AVAILABLE}` in the gate table — otherwise it must be relabelled | zero violations | §6.1 × §6.2 × §5 gate table | `DOCUMENT_CHECK` |
| V-25 | **Method/expected consistency**: every verification row names a concrete instrument (a command, a file, or a cited rule), and no `DOCUMENT_CHECK` row names a resolver, fixture, or generation instance | zero violations | §7 table bytes; mechanical: each `INSTRUMENT` cell non-empty and free of `resolver`/`fixture` tokens when `CLASS = DOCUMENT_CHECK` | `DOCUMENT_CHECK` |
| V-26 | Historical-finding closure **by set difference**: enumerate the source comment lists of every accepted lane and of the `P-MB-1`…`P-MB-18` adjudication; require a 1:1 mapping to a closure row in the revision ledger; report the unmatched complement as a finding | complement empty **or reported** | source lane comment lists vs ledger closure rows | `DOCUMENT_CHECK` over the ledger |
| V-27 | Placeholder scan: `TBD`, `TODO`, unfilled section | zero | `grep -nE 'TBD\|TODO'` | `DOCUMENT_CHECK` |
| V-28 | Authority immutability: blob compare each immutable authority against the value recorded in §1 | blobs match; **authorities listed without a recorded blob must be recorded or marked `NOT_CHECKABLE`** | `git hash-object` | `MACHINE_AVAILABLE_NOW` |
| **V-29+** | **Gate-record integrity**: `S11.tier1_gate_state` is present, equals the tracked run ledger's pre-entry record, and names **every** gate row | zero gaps | ledger + `S11` bytes; `comm` against the gate table's row set | `MACHINE_REQUIRES_TIER1` |
| **V-30+** | **Gate-coverage audit**: every `MACHINE_REQUIRES_TIER1` predicate has ≥1 gate row | zero unguarded | §6.2 class column × gate table predicate column | `DOCUMENT_CHECK` |
| **V-31+** | **Code-count consistency**: every declared count in §3.2 equals the count its own `Checkable as` cell names | zero mismatches | read both cells; count each named table | `DOCUMENT_CHECK` |
| **V-32+** | Runtime default-path fixture (resolver + no-ruling default) | `OWNER_RULING_ABSENT`, `OD1_RETAIN`, B1 applied | requires the Tier-1 resolver | `MACHINE_REQUIRES_TIER1` |
| **V-33+** | Seal re-measurement fixture from `B`'s tree alone | byte-equality with no `codesign` | requires the seal | `MACHINE_REQUIRES_TIER1` |

**Checks this lane would remove or fix** (each stated with the reason its method cannot produce its
expected result): see §8 F-5 (`V-21` false pass), F-6 (`V-25` non-executable), F-1 (`V-24`
one-directional), F-4 (`V-2`/`V-3` under revision-2's intermediate stage rows), F-7 (missing
`INSTRUMENT` column and missing `CONSUMER_PREDICATE` column).

---

## 8. Findings — exact evidence and smallest correct repair

**F-1 — `SUBJECT_MOVED`: the revision base is not frozen (MATERIAL, process).**
`MEASURED`: the working-tree spec was rewritten to blob `08fdcf80…` (1159 lines) at `15:44:41` and again
to blob `3b591855…` (1019 lines) at `15:46:11`, while `HEAD`'s blob stayed `33278b3b…` (774 lines) and
the file remains unstaged (`git status --porcelain` → ` M`). **Smallest correct repair:** the coordinator
commits or reverts the working-tree revision and declares one frozen base SHA for the wave
(AGENTS.md rule 39); this lane's tables are valid against `33278b3b…` and must be re-derived against the
frozen revision.

**F-2 — The four given owner rulings are not recorded anywhere in the repository (MATERIAL, authority).**
`MEASURED`: `grep -rn "GENERATION_SCOPED_ONLY" .` → **0 matches**; `docs/gates/gate0/COORDINATOR_STATE.md:102`
states "owner decisions `OD-1`…`OD-9` remain undecided — none is taken, decided or pre-empted here"; no
tracked document records `OD-6`, `OD-8`, `OD-1(a)` or `OPEN-B2` as *decided*. A revision that cites them as
authority (the revision-2 snapshot does, in its §2.3) asserts an owner act with no tracked provenance —
the `MC-3`/`O-14` class. **Smallest correct repair:** before the revision claims a resolved prerequisite,
record `OD-1(a)`, `OD-6`, `OD-8`, `OD-9` and `OPEN-B2 = GENERATION_SCOPED_ONLY` in one durable tracked
home (the revision run ledger at minimum), and have the revision cite that home by path **and blob**; add
a `DOCUMENT_CHECK` that the cited home exists and contains all four.

**F-3 — Revision 2's gate table leaves five Tier-1 predicates unguarded (MATERIAL, `P-MB-13`).**
`MEASURED`: §13.2 (snapshot `3b591855…`) has 18 rows whose predicate column covers `P8`, `P1`, `P3`,
`P4`, `P2`, `P7`, `P10`, `P16`, `P17`, `P11`, `P12`, `P13`, `P14`, `P15`, `P24`, `P25`, §7.5, `P18`.
`P5`, `P6`, `P9`, `P19`, `P21` are labelled `MACHINE_REQUIRES_TIER1` in §6.2 and have **no row**.
Because `P27` is defined as "every §13.2 prerequisite exists and verifies", a missing row means the
predicate is never gated. **Smallest correct repair:** add one row for each of `P5`, `P6`, `P9`, `P19`,
`P21` (fixtures: a post-`S7` amendment; a reused `policy_decision_id`; a scratch/signature byte mismatch;
an empty-but-present `S6` delta; a perturbation that fails to diverge); add check `V-30+` (§7).

**F-4 — Revision 2's `MACHINE_AVAILABLE_NOW` labels contradict its own gate column (MATERIAL, `P-MB-12`).**
`MEASURED` (snapshot `3b591855…`): §6.2 labels **seven** predicates `MACHINE_AVAILABLE_NOW` (`P13`, `P20`,
`P22`, `P23`, `P24`, `P25`, `P26`) and §6.2's closing line justifies them by *tools*
("`git cat-file`, `git diff`, `git ls-files`, `git hash-object`, `sha256sum`, and the unchanged
entitlement renderer"). But §6.1's definition (line 305) requires **the check and every tool** to exist,
and §13.2's own `Exists today` column records `NO` for `P13` (row 12), `NO` for `P20` (row 1, the frozen
passthrough it re-renders from), and `PARTIAL … the arm-(c) resolver does not exist` / `PARTIAL … no
generator` for `P24` (row 15) and `P25` (row 16). `P23`'s third conjunct inspects `S11`, an artifact type
that does not exist at this base. **Smallest correct repair:** relabel `P13`, `P20`, `P22`, `P23`, `P24`,
`P25` as `MACHINE_REQUIRES_TIER1`, keep `P26` as `MACHINE_AVAILABLE_NOW` (pure `git diff`), and amend the
closing line to say "the tools exist" rather than claiming the checks do; extend `V-24` to check both
directions (§7).

**F-5 — `V-21` can pass while the invariant it names is falsified (MATERIAL, `P-MB-18` / FR4 `B5`).**
`MEASURED`: the implemented scan (`scripts/verify-workspace.sh:228–239`) matches credential patterns only;
no email / common-name / personal-name pattern exists (M20). `MEASURED` (architecture authority §8.2): the
signing leaf CN containing a personal email address is already committed in **7 tracked files**, and
`V-21`'s subject is restricted to *new* tracked evidence, so the check returns zero while the underlying
privacy floor is already violated. This is the `MC-5` class ("a check passes while its invariant is
falsified"). **Smallest correct repair:** (i) declare the scan's regex set in the document; (ii) set the
full-repository check's class to `MACHINE_REQUIRES_TIER1` (the instrument must be built); (iii) keep a
`DOCUMENT_CHECK` scoped explicitly to *this document's text*; and (iv) record the pre-existing 7-file
obligation in the standing-residual register instead of excluding it by the word "new".

**F-6 — `V-25` is not objectively executable (MATERIAL, `P-MB-18`).**
`MEASURED`: `V-25`'s method ("no check states an expected result its method cannot produce, and no
`DOCUMENT_CHECK` requires a resolver or generation instance") is a judgment, not a mechanical operation,
and it names no instrument. The mandate requires every check to be objectively executable or labelled
Tier-1. **Smallest correct repair:** replace it with the two mechanical sub-checks in §7's `V-25` row
(non-empty `INSTRUMENT` cell; no `resolver`/`fixture`/instance token when `CLASS = DOCUMENT_CHECK`).

**F-7 — The mandated columns are absent from the revision's tables (MATERIAL, deliverable shape).**
`MEASURED`: revision-1 §11.1 has no `CONSUMER_PREDICATE` column (code→predicate closure is therefore
unverifiable from the table); revision-2 §12.1 likewise has `Resulting branch` instead of
`CONSUMER_PREDICATE`; both revisions' verification tables have `Check | Method | Expected | Class` with
**no `INSTRUMENT` column**. **Smallest correct repair:** add the `CONSUMER_PREDICATE` column to the
failure-code table (values in §2) and the `INSTRUMENT` column to the verification table (values in §7).

**F-8 — `FUTURE_TIER1` is a fifth, undefined tier label (MATERIAL, `MB-4` recurrence).**
`MEASURED` (snapshot `3b591855…`): §6.1 says "Exactly four classes are used; no other tier label is
admissible", while §14's preamble, `V-29` and `V-30` use `FUTURE_TIER1`. This is the same
undefined-third-label defect as revision-1's `MACHINE (Tier-1 passthrough)`. **Smallest correct repair:**
rename `FUTURE_TIER1` → `MACHINE_REQUIRES_TIER1` in those three places, or add the label to §6.1 (the
rename is smaller and keeps the vocabulary closed).

**F-9 — `BASELINE_ANCHOR_NOT_APPLIED` is reachable only if `P13` is adopted (minor).**
In revision 1 the code's condition ("required but B1 was not applied") is a meta-condition no algorithm
state can produce; the revision-2 snapshot makes it reachable by adding `P13` + the `b1_mandatory`
precondition. **Smallest correct repair:** adopt `P13` with an explicit `b1_mandatory` antecedent (as in
§2/§3.1), or remove the code. Do not keep it without `P13`.

**F-10 — `OWNER_RULING_INAPPLICABLE` owns two conditions under one code (minor, judgment).**
`MEASURED`: the revision-2 row merges `applicable_spec`/`applicable_plan` mismatch and empty `authority`.
Under "ONE semantic condition ⇒ ONE code" this is only defensible if the condition is stated as the single
compound condition "the applicability/authority binding does not hold", with the two sub-cases as
discriminators. **Smallest correct repair:** state that explicitly (recommended, as in §2), or split into
`OWNER_RULING_SPEC_PLAN_MISMATCH` and `OWNER_RULING_AUTHORITY_ABSENT`.

**F-11 — `N1`'s fail-closed cell names only `OWNER_RULING_ABSENT` as non-aborting (minor, internal
inconsistency).** `MEASURED` (snapshot `3b591855…`): every owner-ruling code's `Resulting branch` is
`OD1_RETAIN` (with `continue`), yet `N1`'s cell excepts only `OWNER_RULING_ABSENT`. **Smallest correct
repair:** except every `OD1_RETAIN`-branch code in that cell, and rename the column from "Fails closed
on" to "Branches on", since defaulting to B1 is not a fail-closed abort.

**F-12 — `OWNER_RULING_AMBIGUOUS`'s branch text is self-contradictory (minor).** `MEASURED`
(snapshot `3b591855…`): its `Resulting branch` reads "fail closed to `OD1_RETAIN`", which conflates
abort with default. **Smallest correct repair:** "resolves the default: `OD1_RETAIN`, `b1_mandatory =
true`, lifecycle continues".

**F-13 — `V-28` compares authorities that have no recorded blob (minor, FR4 §8.4).** `MEASURED`:
revision-1 §1.1 records blobs for four authorities but asserts two more
(`docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md` and
`docs/gates/gate0/COORDINATOR_STATE.md`) "byte-unchanged" with no digest. **Smallest correct repair:**
record a blob for each, or mark them `NOT_CHECKABLE` in the check's expected result.

**F-14 — `DOCUMENT_CHECK` is defined but uninstantiated in the predicate table (minor).** `MEASURED`
(snapshot `3b591855…`): all 27 §6.2 predicates are `MACHINE_*`; `DOCUMENT_CHECK` appears only in §14.
That is correct placement, but §6.1 should say so, otherwise a reader infers an unused class.
**Smallest correct repair:** add one clause to §6.1: "`DOCUMENT_CHECK` applies to §14's static checks, not
to §6.2 predicates."

---

## 9. `NOT_OBSERVED` items and attestation

| Item | Status | Basis |
|---|---|---|
| Production resolver, seal, projection, exclusive-create, allowlist, retention generator | `NOT_OBSERVED` (absent at this base) | §1 M1–M14 |
| A tracked target-safety artifact deriving `VALIDATED` | `NOT_OBSERVED` | M17 (v2-bound; C04 and C07 non-`PASS`) |
| `S5`/`S6` ruling instances | `NOT_OBSERVED` (no `docs/gates/gate0/rulings/`) | M2 |
| Seal `S9`/commit `B`, `S10`, `S11`, `S12` instances | `NOT_OBSERVED` (no generation exists) | — |
| Tier-1 runtime execution of any gate row | **not executed in this turn and not claimed** | §0 |
| Owner rulings `OD-1(a)`, `OD-6`, `OD-8`, `OPEN-B2` as *repository-recorded* facts | `NOT_OBSERVED` | M21 |
| Revision-2 candidate as a *reviewable* subject | `NOT_OBSERVED` — uncommitted, unattributed, moving | §0.2 |

**Attestation.** `REVIEW_ONLY`. Exactly one file was written (this memo). No `git add`/`commit`/`push`/
`reset`/`clean`/`checkout`/`stash`, no branch or worktree change, no spec/audit/contract/plan/code/test/
schema/script/`COORDINATOR_STATE.md`/`main` modification. No build, sign, codesign mutation, `swift
build`, live probe, network/provider call, model download, dependency install, or nested delegation. No
runtime `PASS` is claimed. No personal value (name, email, certificate common name, or a user home path)
was transcribed into this memo or into any quoted command output; personal-data and credential classes are
referred to by class only. Model/reasoning reported in §0.4 from supported runtime config only.

---

**LANE_D_COMPLETE** — with the revision-level conditions recorded, not hidden: `SUBJECT_MOVED` (F-1), the
owner rulings are not repository-recorded (F-2), and revision 2's target-safety option (A) is not
implementable as written (F-3/F-4 plus §6.2), for which this lane recommends option (B).
